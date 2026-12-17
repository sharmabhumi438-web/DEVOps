const express = require("express");
const app = express();
app.use(express.json());
const users = { 1: { id: 1, name: "Alice" } };
app.get("/users/:id", (req, res) => {
  const user = users[req.params.id];
  user ? res.json(user) : res.status(404).json({ error: "Not found" });
});
app.post("/users", (req, res) => {
  const id = Date.now();
  users[id] = { id, ...req.body };
  res.status(201).json(users[id]);
});
app.listen(3000, () => console.log("REST on http://localhost:3000"));
