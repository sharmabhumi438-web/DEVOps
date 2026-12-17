const WebSocket = require("ws");
const ws = new WebSocket("ws://localhost:8080");
ws.onopen = () => ws.send("Hello!");
ws.onmessage = (e) => { console.log(e.data); ws.close(); };
