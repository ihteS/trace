"use client";
import { useState } from "react";
import { UploadForm } from "@/components/datasets/upload-form";
import { DatasetList } from "@/components/datasets/dataset-list";
import { Panel } from "@/components/ui/panel";
export default function DatasetsPage() { const [refreshKey, setRefreshKey] = useState(0); return <><div className="page-heading"><div><p className="eyebrow">DATA LIBRARY</p><h1>Datasets</h1><p>Upload source data and track its preparation status.</p></div></div><div className="dashboard-grid"><Panel title="Upload dataset"><UploadForm onUploaded={() => setRefreshKey(key => key + 1)}/></Panel><Panel title="Your datasets"><DatasetList refreshKey={refreshKey}/></Panel></div></>; }
