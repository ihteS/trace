import { Panel } from "@/components/ui/panel";
import { hosted } from "@/lib/api";

export default function SettingsPage() {
  return <>
    <div className="page-heading"><div><p className="eyebrow">CONFIGURATION</p><h1>Settings</h1>
      <p>{hosted ? "Hosted" : "Local"} workspace defaults</p></div></div>
    <div className="dashboard-grid">
      <Panel title="Data and privacy">
        <p className="muted mb-4">Local folder mode reads files on this device. The folder connection and last 20 investigations stay in this browser after sign-out. Use Disconnect in Local folder to clear them.</p>
        <p className="muted">{hosted ? "Your uploads, profiles and results are saved in private Vercel Blob storage. Uploads are limited to 4 MB."
          : "This workspace is for one local user. Uploaded files are saved on disk. Profiles and investigation results are stored in PostgreSQL."}</p>
        <p className="muted mt-4">{hosted ? "Anyone with your owner key can access this workspace. Keep it private and sign out on shared devices."
          : "Anyone with access to this workspace can view saved data. Keep both servers on loopback."}</p>
      </Panel>
      <Panel title="Calculations">
        <p className="muted mb-4">Local folder questions use column names and filters directly in the browser. They never go to the AI service.</p>
        <p className="muted">{hosted ? "TRACE handles structured questions directly. For other questions, a small Qwen model runs on the TRACE server using your question, column names and types."
          : "Local AI reads your question, column names and types."} TRACE checks the requested calculation and runs it against the uploaded file.</p>
        <p className="muted mt-4">CSV files must use UTF-8 and commas. For Excel, TRACE reads the first worksheet. Replace formulas with values before uploading.</p>
      </Panel>
    </div>
  </>;
}
