// src/pages/Login.jsx
import { useState } from "react";
import API from "../api";
import { useNavigate } from "react-router-dom";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [msg, setMsg] = useState("");

  const navigate = useNavigate();

  async function handleLogin(e) {
    e.preventDefault();
    try {
      const res = await API.post("/login", { email, password });
      localStorage.setItem("user", JSON.stringify(res.data));
      navigate("/chat");
    } catch (err) {
      setMsg("Invalid credentials");
    }
  }

  return (
    <div style={styles.container}>
      <h2>Login</h2>
      <form onSubmit={handleLogin} style={styles.form}>
        <input placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} />
        <input type="password" placeholder="Password"
               value={password} onChange={e=>setPassword(e.target.value)} />
        <button>Login</button>
      </form>
      <p>{msg}</p>
      <a href="/signup">Create account</a>
    </div>
  );
}

const styles = {
  container: { width: 300, margin: "auto", paddingTop: 80 },
  form: { display: "flex", flexDirection: "column", gap: 10 }
};
