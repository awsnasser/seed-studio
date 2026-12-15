//! Private Apple Silicon worker. No HTTP listener, user-defined executable or API key.
use crate::core::{new_id, Core, Emitter};
use crate::error::{AppError, Res};
use crate::provider::{ImageRequest, ImageResult};
use serde_json::{json, Value};
use std::fs;
use std::io::{BufRead, BufReader};
use std::os::unix::fs::DirBuilderExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::{Arc, Mutex, atomic::{AtomicBool, Ordering}};
use std::time::{Duration, Instant};

pub const KEY: &str = "ideogram-4.6-local";
pub const MODEL: &str = "ideogram-4.6-dev-mlx-q4";
const REV: &str = "11dc4468b60da7dc339d8696c8ddfe59da70c441";
const LICENCE: &str = "https://github.com/ideogram-oss/ideogram4.6/blob/main/model_licenses/LICENSE-IDEOGRAM-4-6-NON-COMMERCIAL";

fn error(message: impl Into<String>) -> AppError { AppError::new("local_engine", message) }

#[derive(Default)]
pub struct LocalEngine {
    // Only the desktop host sets this path. The dev HTTP bridge cannot install software.
    pub resources: Option<PathBuf>,
    state: Arc<Mutex<Option<Task>>>,
}

struct Task {
    id: String,
    cancel: Arc<AtomicBool>,
    progress: Value,
}

struct Guard(Arc<Mutex<Option<Task>>>);
impl Drop for Guard {
    fn drop(&mut self) { *self.0.lock().unwrap() = None; }
}

fn root(core: &Core) -> PathBuf { core.data_dir.join("local/ideogram46") }
fn python(root: &Path) -> PathBuf { root.join("venv/bin/python3") }
fn installer() -> Option<PathBuf> {
    for version in ["3.12", "3.11", "3.13"] {
        for dir in ["/opt/homebrew/bin", "/usr/local/bin", &format!("/Library/Frameworks/Python.framework/Versions/{version}/bin")] {
            let path = Path::new(dir).join(format!("python{version}"));
            if path.is_file() { return Some(path); }
        }
    }
    None
}

pub fn ready(core: &Core) -> bool {
    let dir = root(core);
    if core.local.resources.is_none() || !python(&dir).is_file() { return false; }
    let Some(data) = fs::read(dir.join("verified.json")).ok().and_then(|v| serde_json::from_slice::<Value>(&v).ok()) else { return false };
    data["revision"] == REV && data["files"].as_object().is_some_and(|files| {
        files.len() == 20 && files.iter().all(|(path, size)| {
            path.split('/').all(|x| !matches!(x, "" | "." | "..")) &&
            fs::metadata(dir.join("model").join(path)).is_ok_and(|m| m.is_file() && Some(m.len()) == size.as_u64())
        })
    })
}

pub fn status(core: &Core) -> Value {
    let task = core.local.state.lock().unwrap().as_ref().map(|t| t.progress.clone());
    json!({"ready": ready(core), "supported": cfg!(all(target_os="macos",target_arch="aarch64")) && core.local.resources.is_some(),
           "python": installer().is_some(), "task":task, "licence": LICENCE})
}

pub fn show_terms(policy: bool) -> Res<Value> {
    let url = if policy { "https://ideogram.ai/legal/usage-policy" } else { LICENCE };
    Command::new("/usr/bin/open").arg(url).spawn()?;
    Ok(Value::Null)
}

pub fn stop_setup(core: &Core) {
    if let Some(t) = core.local.state.lock().unwrap().as_ref().filter(|t| t.id == "setup") {
        t.cancel.store(true, Ordering::SeqCst);
    }
}

fn start(core: &Core, id: &str, flag: Arc<AtomicBool>) -> Res<Guard> {
    let mut state = core.local.state.lock().unwrap();
    if state.is_some() { return Err(error("Ideogram is busy. Wait for the current local task to finish.")); }
    *state = Some(Task {id: id.into(), cancel: flag, progress: json!({"id":id, "message":"Preparing Ideogram"})});
    Ok(Guard(core.local.state.clone()))
}

pub async fn install(core: &Core, accepted: bool) -> Res<Value> {
    if !accepted { return Err(error("Review and accept the Ideogram model terms before downloading.")); }
    if !cfg!(all(target_os="macos",target_arch="aarch64")) { return Err(error("Use an Apple Silicon Mac.")); }
    let py = installer().ok_or_else(|| error("Install Python 3.12 for Apple Silicon, then retry."))?;
    let worker = worker(core)?;
    let dir = root(core);
    let flag = Arc::new(AtomicBool::new(false));
    let guard = start(core, "setup", flag.clone())?;
    let emitter = core.emitter.clone();
    tokio::task::spawn_blocking(move || {
        fs::create_dir_all(&dir)?;
        launch(&guard, emitter, flag, &py, &worker, &dir, None)
    }).await.map_err(|_| error("The local installer stopped."))??;
    if !ready(core) { return Err(error("Installation is incomplete. Resume it in Settings.")); }
    Ok(status(core))
}

fn worker(core: &Core) -> Res<PathBuf> {
    core.local.resources.as_ref().map(|p| p.join("worker.py")).filter(|p| p.is_file())
        .ok_or_else(|| error("Open the Seed Studio desktop app to use local generation."))
}

struct Job(PathBuf);
impl Drop for Job {
    fn drop(&mut self) { let _ = fs::remove_dir_all(&self.0); }
}

pub async fn render(core: &Core, run: &str, req: ImageRequest, flag: Arc<AtomicBool>) -> Res<ImageResult> {
    if !ready(core) { return Err(error("Set up Ideogram in Settings → Local images first.")); }
    if req.model != MODEL || req.images.len() > 4 { return Err(error("Invalid local model or more than four references.")); }
    let worker = worker(core)?;
    let dir = root(core);
    let guard = start(core, run, flag.clone())?;
    let emitter = core.emitter.clone();
    tokio::task::spawn_blocking(move || {
        let path = dir.join(format!("job-{}", new_id()));
        fs::DirBuilder::new().mode(0o700).create(&path)?;
        let job = Job(path);
        let seed = uuid::Uuid::new_v4().as_u128() as u32;
        let spec = json!({"prompt":req.prompt, "settings":req.settings, "seed":seed, "references":req.images.len()});
        fs::write(job.0.join("request.json"), serde_json::to_vec(&spec)?)?;
        for (i, (_, bytes)) in req.images.iter().enumerate() {
            fs::write(job.0.join(format!("ref-{i}")), bytes)?;
        }
        launch(&guard, emitter, flag, &python(&dir), &worker, &dir, Some(&job.0))?;
        let output = job.0.join("output.png");
        if fs::metadata(&output)?.len() > 64 * 1024 * 1024 { return Err(error("Local image too large.")); }
        let bytes = fs::read(output)?;
        if !bytes.starts_with(b"\x89PNG\r\n\x1a\n") { return Err(error("The local engine did not return a PNG.")); }
        Ok(ImageResult { bytes, model: req.model, usage: Some(json!({"seed":seed,"input_images":req.images.len()})) })
    }).await.map_err(|_| error("The local worker stopped."))?
}

fn launch(guard: &Guard, emitter: Arc<dyn Emitter>, flag: Arc<AtomicBool>, py: &Path, worker: &Path, dir: &Path, job: Option<&Path>) -> Res<()> {
    let mut command = Command::new(py);
    command.args(["-I", "-B", "-u"]).arg(worker).arg(if job.is_some() {"render"} else {"setup"}).arg(dir)
        .current_dir(dir).env_clear().env("PATH", "/usr/bin:/bin:/usr/sbin:/sbin")
        .env("HOME",dir).env("HF_HUB_OFFLINE","1").env("TOKENIZERS_PARALLELISM","false")
        .stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null());
    if let Some(path) = job { command.arg(path); }
    let mut child = command.spawn().map_err(|_| error("Cannot start local Python. Repair Ideogram in Settings."))?;
    let stdout = child.stdout.take().unwrap();
    let state = guard.0.clone();
    let reader = std::thread::spawn(move || {
        let mut failure = None;
        for line in BufReader::new(stdout).lines().map_while(Result::ok) {
            let Ok(mut data) = serde_json::from_str::<Value>(&line) else {continue};
            if let Some(e) = data["error"].as_str() { failure = Some(e.to_string()); continue; }
            if !data["message"].is_string() { continue; }
            if let Some(task) = state.lock().unwrap().as_mut() {
                data["id"] = json!(task.id);
                task.progress = data.clone();
            }
            emitter.emit("local-progress",data);
        }
        failure
    });
    let since = Instant::now();
    let limit = Duration::from_secs(if job.is_some() { 3600 } else { 14400 });
    loop {
        if let Some(status) = child.try_wait()? {
            let failure = reader.join().ok().flatten();
            if !status.success() {
                return Err(error(failure.unwrap_or_else(|| format!("Local worker exited ({status}). Check Metal, memory and the installation in Settings."))));
            }
            return Ok(());
        }
        if flag.load(Ordering::SeqCst) || since.elapsed() > limit {
            let _ = child.kill();
            let _ = child.wait();
            let _ = reader.join();
            return Err(error(if flag.load(Ordering::SeqCst) {"Local task stopped."} else {"Local task timed out."}));
        }
        std::thread::sleep(Duration::from_millis(120));
    }
}
