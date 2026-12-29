import { act, renderHook } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { useFolderRefresh } from "@/hooks/use-folder-refresh";
import { listSources, recall } from "@/lib/local/storage";

vi.mock("@/lib/local/storage", () => ({
  recall: vi.fn(), listSources: vi.fn(), persistRefresh: vi.fn(),
}));

function setup() {
  vi.useFakeTimers();
  const folder = { queryPermission: vi.fn().mockResolvedValue("granted"), requestPermission: vi.fn() };
  vi.mocked(recall).mockResolvedValue({ id: "one", history: [], folder: folder as unknown as FileSystemDirectoryHandle });
  vi.mocked(listSources).mockResolvedValue([]);
  const props = { id: "one", selected: "", setConnection: vi.fn(), setSources: vi.fn(), setProfile: vi.fn() };
  return { ...renderHook(() => useFolderRefresh(props)), props, folder };
}

async function tick(ms: number) {
  await act(async () => { await vi.advanceTimersByTimeAsync(ms); });
}

afterEach(() => {
  vi.restoreAllMocks();
  vi.resetAllMocks();
  vi.useRealTimers();
});

it("polls automatically, pauses when hidden, catches up and stops on unmount", async () => {
  const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  const { unmount } = setup();
  await tick(4999);
  expect(listSources).toHaveBeenCalledTimes(1);
  await tick(1);
  expect(listSources).toHaveBeenCalledTimes(2);
  hidden.mockReturnValue(true);
  document.dispatchEvent(new Event("visibilitychange"));
  await tick(15000);
  expect(listSources).toHaveBeenCalledTimes(2);
  hidden.mockReturnValue(false);
  document.dispatchEvent(new Event("visibilitychange"));
  await tick(0);
  expect(listSources).toHaveBeenCalledTimes(3);
  unmount();
  await tick(10000);
  expect(listSources).toHaveBeenCalledTimes(3);
});

it("requires a user gesture to restore permission", async () => {
  const { folder, props, unmount } = setup();
  folder.queryPermission.mockResolvedValue("prompt");
  await tick(0);
  expect(folder.requestPermission).not.toHaveBeenCalled();
  expect(listSources).not.toHaveBeenCalled();
  expect(props.setSources).toHaveBeenCalledWith(undefined);
  unmount();
});
