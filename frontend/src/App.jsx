
import { useState } from "react";
import "./App.css";

const menu = [
  "Overview", "Feeders", "Transformers", "Network View",
  "Work Queues", "Inspections", "Meter Next",
  "Evaluation", "Data Quality", "Audit Trail"
];

const feeders = [
  { id: "FD-001", name: "Avadi Central", loss: 18.6, trend: "+2.1%", status: "High" },
  { id: "FD-002", name: "Pattabiram East", loss: 14.2, trend: "-0.8%", status: "Review" },
  { id: "FD-003", name: "Ambattur Industrial", loss: 11.8, trend: "-1.4%", status: "Normal" },
  { id: "FD-004", name: "Thirumullaivoyal", loss: 9.7, trend: "+0.3%", status: "Normal" }
];

const transformers = [
  { id: "DTR-1042", feeder: "Avadi Central", gap: 51.4, low: 34.2, high: 68.6, confidence: 82, resolvable: true, cause: "Possible mapping error" },
  { id: "DTR-1088", feeder: "Avadi Central", gap: 41.1, low: 25.4, high: 56.8, confidence: 71, resolvable: true, cause: "Billing validation" },
  { id: "DTR-2031", feeder: "Pattabiram East", gap: 33.7, low: 0, high: 58.2, confidence: 38, resolvable: false, cause: "Insufficient observability" },
  { id: "DTR-3094", feeder: "Ambattur Industrial", gap: 33.7, low: 12.1, high: 49.3, confidence: 76, resolvable: true, cause: "Technical loss assessment" }
];

const tickets = [
  { id: "T-2401", team: "Registry", dtr: "DTR-1042", issue: "Mapping review", status: "Open" },
  { id: "T-2402", team: "Desk", dtr: "DTR-1088", issue: "Billing validation", status: "In review" },
  { id: "T-2403", team: "Engineering", dtr: "DTR-2031", issue: "Metering assessment", status: "Open" },
  { id: "T-2404", team: "Vigilance", dtr: "DTR-3094", issue: "Field inspection", status: "Pending" }
];

function App() {
  const [page, setPage] = useState("Overview");
  const [selected, setSelected] = useState(transformers[0]);
  const [threshold, setThreshold] = useState(25000);
  const [signed, setSigned] = useState(false);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="logo">G</div>
          <div>
            <h2>GridSight</h2>
            <small>ENERGY INTELLIGENCE</small>
          </div>
        </div>

        <p className="nav-title">MAIN MENU</p>

        {menu.map((item, index) => (
          <button
            key={item}
            className={page === item ? "nav active" : "nav"}
            onClick={() => setPage(item)}
          >
            <span>{["◫", "▤", "⚡", "⌘", "☷", "◎", "+", "▥", "✓", "◷"][index]}</span>
            {item}
          </button>
        ))}

        <div className="sidebar-footer">
          <b>Offline-ready system</b>
          <small>Demonstration workspace</small>
        </div>
      </aside>

      <main className="main">
        <header>
          <span>GridSight / {page}</span>
          <span className="demo-label">● SIMULATED DATA</span>
        </header>

        <section className="content">
          <div className="heading">
            <div>
              <small>ODISHA ENERGY INNOVATION HACKATHON 2027</small>
              <h1>{page === "Overview" ? "Energy Intelligence Overview" : page}</h1>
              <p>Distribution loss monitoring and operational intelligence.</p>
            </div>
            <span className="demo-tag">DEMO MODE</span>
          </div>

          {page === "Overview" && (
            <>
              <div className="kpis">
                {[
                  ["Feeders monitored", "24"],
                  ["Aggregate energy gap", "1,284 MWh"],
                  ["High priority feeders", "06"],
                  ["Metering coverage", "18.6%"]
                ].map(([label, value]) => (
                  <div className="card kpi" key={label}>
                    <p>{label}</p>
                    <h2>{value}</h2>
                    <small>Illustrative demo value</small>
                  </div>
                ))}
              </div>

              <div className="card">
                <h3>Feeder Priority Ranking</h3>
                <p className="muted">Illustrative distribution loss indicators</p>
                <table>
                  <thead>
                    <tr>
                      <th>Feeder</th>
                      <th>ID</th>
                      <th>Loss %</th>
                      <th>Trend</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {feeders.map(f => (
                      <tr key={f.id} onClick={() => setPage("Feeders")}>
                        <td>{f.name}</td>
                        <td>{f.id}</td>
                        <td>{f.loss}%</td>
                        <td>{f.trend}</td>
                        <td><span className="status">{f.status}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="card">
                <h3>System Overview</h3>
                <div className="overview-grid">
                  <div><b>4</b><small>Demo feeders</small></div>
                  <div><b>4</b><small>Sample transformers</small></div>
                  <div><b>4</b><small>Operational queues</small></div>
                  <div><b>10</b><small>Dashboard modules</small></div>
                </div>
              </div>
            </>
          )}

          {page === "Feeders" && (
            <div className="card">
              <h3>Feeder Monitoring</h3>
              <table>
                <thead><tr><th>Feeder</th><th>Loss</th><th>Trend</th><th>Status</th></tr></thead>
                <tbody>{feeders.map(f => (
                  <tr key={f.id}><td>{f.name}</td><td>{f.loss}%</td><td>{f.trend}</td><td>{f.status}</td></tr>
                ))}</tbody>
              </table>
            </div>
          )}

          {page === "Transformers" && (
            <div className="card">
              <h3>Transformer Reconciliation</h3>
              <p className="muted">Select a transformer to inspect its uncertainty interval.</p>
              <table>
                <thead><tr><th>Transformer</th><th>Gap</th><th>Confidence</th><th>Resolution</th></tr></thead>
                <tbody>{transformers.map(t => (
                  <tr key={t.id} onClick={() => setSelected(t)}>
                    <td>{t.id}</td><td>{t.gap} MWh</td><td>{t.confidence}%</td>
                    <td>{t.resolvable ? "Resolvable" : "Not resolvable"}</td>
                  </tr>
                ))}</tbody>
              </table>
              <div className="detail">
                <h3>{selected.id} – Transformer Details</h3>
                <p>Estimated gap: {selected.gap} MWh</p>
                <p>90% interval: {selected.low} – {selected.high} MWh</p>
                <p>Cause hypothesis: {selected.cause}</p>
                <p>Confidence: {selected.confidence}%</p>
                <button className="primary" onClick={() => setSigned(!signed)}>
                  {signed ? "✓ Human sign-off recorded (demo)" : "Request human sign-off"}
                </button>
              </div>
            </div>
          )}

          {page === "Network View" && (
            <div className="card network">
              <h3>Radial Feeder Network</h3>
              <p>Illustrative schematic topology</p>
              <div className="node">33/11 kV Substation</div>
              <div className="connector"></div>
              <div className="node">Feeder FD-001</div>
              <div className="connector"></div>
              <div className="network-row">
                {transformers.slice(0, 3).map(t => (
                  <button className="node" key={t.id} onClick={() => {
                    setSelected(t);
                    setPage("Transformers");
                  }}>{t.id}</button>
                ))}
              </div>
            </div>
          )}

          {page === "Work Queues" && (
            <div className="queue-grid">
              {["Desk", "Engineering", "Registry", "Vigilance"].map(team => (
                <div className="card" key={team}>
                  <h3>{team} Queue</h3>
                  {tickets.filter(t => t.team === team).map(t => (
                    <div className="ticket" key={t.id}>
                      <b>{t.id} · {t.dtr}</b>
                      <p>{t.issue}</p>
                      <span>{t.status}</span>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          )}

          {page === "Inspections" && (
            <div className="card">
              <h3>Inspection Prioritisation</h3>
              <p>Adjust the minimum expected recovery value.</p>
              <h2>₹{threshold.toLocaleString("en-IN")}</h2>
              <input type="range" min="5000" max="100000" step="5000"
                value={threshold} onChange={e => setThreshold(Number(e.target.value))} />
              <table>
                <thead><tr><th>Transformer</th><th>Net value</th><th>Recommendation</th></tr></thead>
                <tbody>{transformers.map((t, i) => {
                  const value = [48000, 31000, 0, 18000][i];
                  return <tr key={t.id}>
                    <td>{t.id}</td><td>₹{value.toLocaleString("en-IN")}</td>
                    <td>{!t.resolvable ? "Abstain" : value >= threshold ? "Inspect" : "Below threshold"}</td>
                  </tr>;
                })}</tbody>
              </table>
              <p className="muted">All recommendations require human approval.</p>
            </div>
          )}

          {page === "Meter Next" && (
            <div className="card">
              <h3>Meter Placement Ranking</h3>
              <table>
                <thead><tr><th>Rank</th><th>Transformer</th><th>Variance reduction</th><th>Meter cost</th></tr></thead>
                <tbody>{transformers.map((t, i) => (
                  <tr key={t.id}>
                    <td>#{i + 1}</td><td>{t.id}</td>
                    <td>{[31.4, 24.8, 18.2, 12.6][i]}%</td>
                    <td>₹{[18000, 16500, 19000, 17500][i].toLocaleString("en-IN")}</td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          )}

          {page === "Evaluation" && (
            <div className="card">
              <h3>Model Evaluation</h3>
              <p className="muted">Illustrative placeholder results – not measured performance.</p>
              <table>
                <thead><tr><th>Model</th><th>Interval coverage</th><th>Precision @ 5</th><th>MAE</th></tr></thead>
                <tbody>
                  <tr><td>GridSight</td><td>91.2%</td><td>0.78</td><td>8.4 MWh</td></tr>
                  <tr><td>Proportional-share baseline</td><td>76.5%</td><td>0.52</td><td>15.8 MWh</td></tr>
                  <tr><td>Historical average</td><td>72.1%</td><td>0.46</td><td>18.2 MWh</td></tr>
                </tbody>
              </table>
            </div>
          )}

          {page === "Data Quality" && (
            <div className="card">
              <h3>Data Quality Report</h3>
              <table>
                <thead><tr><th>Feeder</th><th>Estimated reads</th><th>Mapping suspects</th><th>Meter coverage</th></tr></thead>
                <tbody>{feeders.map((f, i) => (
                  <tr key={f.id}><td>{f.name}</td><td>{[14.2, 18.6, 7.4, 11.1][i]}%</td><td>{[3, 2, 1, 1][i]}</td><td>{[82, 76, 94, 88][i]}%</td></tr>
                ))}</tbody>
              </table>
            </div>
          )}

          {page === "Audit Trail" && (
            <div className="card">
              <h3>Audit Trail and Human Oversight</h3>
              {tickets.map(t => (
                <div className="ticket" key={t.id}>
                  <b>{t.id} – {t.team}</b>
                  <p>{t.issue}</p>
                  <span>{t.status}</span>
                </div>
              ))}
            </div>
          )}

          <footer>GridSight · Demonstration prototype · Synthetic data only</footer>
        </section>
      </main>
    </div>
  );
}

export default App;
