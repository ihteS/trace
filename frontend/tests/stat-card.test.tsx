import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { StatCard } from "../components/dashboard/stat-card";

describe("StatCard", () => { it("shows label, value and note", () => { render(<StatCard label="Datasets" value="3" note="Ready" />); expect(screen.getByText("Datasets")).toBeTruthy(); expect(screen.getByText("3")).toBeTruthy(); expect(screen.getByText("Ready")).toBeTruthy(); }); });
