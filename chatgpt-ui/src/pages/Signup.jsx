// src/pages/Signup.jsx
import { useState } from "react";
import API from "../api";
import { useNavigate } from "react-router-dom";

export default function Signup() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [msg, setMsg] = useState("");

  const navigate = useNavigate();

  async function handleSignup(e) {
    e.preventDefault();
    try {
      await API.post("/signup", { email, password });
      navigate("/");
    } catch (err) {
      setMsg("Email already exists");
    }
  }

  return (
    <div style={styles.container}>
      <h2>Signup</h2>
      <form onSubmit={handleSignup} style={styles.form}>
        <input placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} />
        <input type="password" placeholder="Password"
               value={password} onChange={e=>setPassword(e.target.value)} />
        <button>Create Account</button>
      </form>
      <p>{msg}</p>
      <a href="/">Back to login</a>
    </div>
  );
}

const styles = {
  container: { width: 300, margin: "auto", paddingTop: 80 },
  form: { display: "flex", flexDirection: "column", gap: 10 }
};
