import { Panel } from "@/components/ui/panel";

export default function SettingsPage() {
  return <>
    <div className="page-heading"><div><p className="eyebrow">CONFIGURATION</p><h1>Settings</h1>
      <p>Local workspace defaults</p></div></div>
    <div className="dashboard-grid">
      <Panel title="Data and privacy">
        <p className="muted">This workspace is for one local user. Uploaded files are saved on disk. Profiles and investigation results are stored in PostgreSQL.</p>
        <p className="muted mt-4">Anyone with access to this workspace can view saved data. Keep both servers on loopback.</p>
      </Panel>
      <Panel title="Calculations">
        <p className="muted">Local AI reads your question, column names and types. TRACE checks the requested calculation and runs it against the uploaded file. Simple questions use exact matches.</p>
        <p className="muted mt-4">CSV files must use UTF-8 and commas. For Excel, TRACE reads the first worksheet. Replace formulas with values before uploading.</p>
      </Panel>
    </div>
  </>;
}
