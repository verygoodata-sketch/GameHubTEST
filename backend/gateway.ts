import "dotenv/config";
import { createServer } from "node:http";
import { POST } from "../src/db/gateway";
if (!process.env.BRIDGE_SECRET) throw Error("Задайте BRIDGE_SECRET в .env");
createServer(async (req, res) => {
  if (req.method !== "POST" || req.url !== "/api/internal") {
    res.writeHead(404).end();
    return;
  }
  try {
    const body: Buffer[] = [];
    for await (const chunk of req) body.push(chunk);
    const response = await POST(
      new Request("http://localhost/api/internal", {
        method: "POST",
        headers: { "x-bridge": req.headers["x-bridge"]?.toString() || "" },
        body: Buffer.concat(body),
      }),
    );
    res
      .writeHead(response.status, { "Content-Type": "application/json" })
      .end(await response.text());
  } catch {
    res.writeHead(500).end();
  }
}).listen(3001, "127.0.0.1", () => console.log("Drizzle: 127.0.0.1:3001"));
