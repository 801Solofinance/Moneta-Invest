import { spawn } from "child_process";
import path from "path";

const pythonProcess = spawn("python", ["main.py"], {
  cwd: process.cwd(),
  stdio: "inherit",
  env: process.env,
});

pythonProcess.on("error", (err) => {
  console.error("Failed to start Flask app:", err);
  process.exit(1);
});

pythonProcess.on("close", (code) => {
  console.log(`Flask app exited with code ${code}`);
  process.exit(code || 0);
});

process.on("SIGTERM", () => {
  pythonProcess.kill("SIGTERM");
});

process.on("SIGINT", () => {
  pythonProcess.kill("SIGINT");
});
