import { useEffect, useState } from "react";
import { listen, rpc } from "../api";
import { AppState, useShell } from "../shared";

export type LocalTask = { id: string; message: string; fraction?: number | null };
export type LocalStatus = { ready: boolean; python: boolean; supported: boolean; task: LocalTask | null };

export function useLocalProgress(id: string) {
  const [task, setTask] = useState<LocalTask | null>(null);
  useEffect(() => {
    setTask(null);
    return listen("local-progress", (p) => { if (p.id === id) setTask(p); });
  }, [id]);
  return task;
}

export function LocalImages() {
  const { app, setApp, toast } = useShell();
  const [accepted, accept] = useState(false);
  const [working, setWorking] = useState(false);
  const [info, setInfo] = useState(app.local);
  const [failure, setFailure] = useState("");
  const progress = useLocalProgress("setup");
  const model = app.models.find((m) => m.local);
  const installing = working || info.task?.id === "setup";
  const state = working ? progress : info.task;
  const checked = info.ready && app.imageModel === model?.key;

  useEffect(() => {
    let alive = true;
    const refresh = () => rpc<LocalStatus>("local_status").then((s) => { if (alive) setInfo(s); }).catch(() => {});
    void refresh();
    const timer = window.setInterval(refresh, 1200);
    return () => { alive = false; window.clearInterval(timer); };
  }, []);

  const install = async () => {
    if (!accepted || installing) return;
    setWorking(true);
    setFailure("");
    try {
      setInfo(await rpc<LocalStatus>("local_install", { accepted }));
      toast("Ideogram is ready. Select it from any image model menu.");
    } catch (e) {
      setFailure((e as Error).message);
      toast((e as Error).message, "error");
    } finally {
      setWorking(false);
      setApp(await rpc<AppState>("app_state"));
    }
  };
  const useDefault = async () => {
    if (!model) return;
    setApp(await rpc<AppState>("setting_set", { key: "image_model", value: model.key }));
    toast("New image nodes and Image mode now use Ideogram on this Mac.");
  };

  return (
    <section className="local-setup" aria-label="Local images">
      <div className="row">
        <h3 className="grow">Local images</h3>
        <span className={info.ready ? "badge ok" : "badge"}>{installing ? "Installing" : info.ready ? "Ready" : "Optional"}</span>
      </div>
      <div className="local-card">
        <div className="row">
          <div className="grow">
            <b>Ideogram 4.6 Dev</b>
            <div className="muted small">MLX 4-bit · Apple Silicon · 1 or 2 MP · Up to 4 references</div>
          </div>
          {info.ready && !installing && (checked ? <b className="small ok">Default for new images</b> :
            <button className="btn primary small" onClick={useDefault}>Use as default</button>)}
        </div>
        <p className="small">Generate and edit images on this Mac without a BytePlus key. Chat, the canvas assistant and video use the separate provider below.</p>
        {!info.supported ? <p className="warn">Open the Apple Silicon desktop app for local generation.</p> :
          !info.python && !info.ready ? <p className="warn">Install Python 3.12 for Apple Silicon from python.org or Homebrew, then reopen Settings.</p> :
          installing ? <div className="row" role="status">
            <div className="grow"><span className="small">{state?.message ?? "Preparing installation…"}</span>
              <progress value={state?.fraction ?? undefined} max={1} /></div>
            <button className="btn small" onClick={() => void rpc("local_cancel")}>Stop setup</button>
          </div> : (
            <details open={!info.ready}>
              <summary>{info.ready ? "Verify or repair installation" : "Install on this Mac"}</summary>
              <p className="muted small">Downloads 9.66 GB of model files from Hugging Face and installs Python libraries from PyPI. Allow 11 GB free. Interrupted model downloads can resume.</p>
              <div className="row">
                <button className="local-link" onClick={() => void rpc("local_terms")}>Model agreement ↗</button>
                <button className="local-link" onClick={() => void rpc("local_terms", { policy: true })}>Usage policy ↗</button>
              </div>
              <div className="row">
                <label className="grow small"><input type="checkbox" checked={accepted} onChange={(e) => accept(e.target.checked)} /> I accept the Ideogram 4.6 model agreement and usage policy.</label>
                <button className="btn accent small" disabled={!accepted || !!info.task} onClick={install}>
                  {info.ready ? "Verify & repair" : "Install or resume"}
                </button>
              </div>
            </details>
          )}
        {failure && <div role="alert" className="warn small">{failure}</div>}
        <div className="muted small">Model © Ideogram, Inc. · MLX conversion by Ouinche · Inference code by Mr. Bizarro (MIT)</div>
      </div>
    </section>
  );
}
