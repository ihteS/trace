import { DatasetDetail } from "@/components/datasets/detail";

export default async function ProfilePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <DatasetDetail id={id}/>;
}
