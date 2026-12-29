export default async function stop() {
  await fetch("http://127.0.0.1:54329/test/stop", { method: "POST" });
}
