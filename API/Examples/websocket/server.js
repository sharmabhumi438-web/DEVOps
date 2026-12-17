const { WebSocketServer } = require("ws");
const wss = new WebSocketServer({ port: 8080 });
wss.on("connection", (ws) => {
  ws.on("message", (msg) => {
    wss.clients.forEach((c) => c.send(`Someone said: ${msg}`));
  });
});
console.log("WebSocket on ws://localhost:8080");
