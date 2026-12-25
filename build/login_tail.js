const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
document.getElementById("eye").addEventListener("click", () => {
  const i = document.getElementById("pw");
  i.type = i.type === "password" ? "text" : "password"; i.focus();
});
async function tryOpen(e, pw){
  try{
    const base = await crypto.subtle.importKey("raw", pw, "PBKDF2", false, ["deriveKey"]);
    const key = await crypto.subtle.deriveKey({name:"PBKDF2", salt:b64(e.salt), iterations:e.iter, hash:"SHA-256"}, base, {name:"AES-GCM", length:256}, false, ["decrypt"]);
    const plain = await crypto.subtle.decrypt({name:"AES-GCM", iv:b64(e.iv)}, key, b64(e.ct));
    return new TextDecoder().decode(plain);
  }catch(x){ return null; }
}
document.getElementById("f").addEventListener("submit", async ev => {
  ev.preventDefault();
  const btn = document.getElementById("go"), err = document.getElementById("err");
  btn.disabled = true; btn.textContent = "Membuka…"; err.textContent = "";
  const pw = new TextEncoder().encode(document.getElementById("pw").value);
  for (const e of ENC) {
    const html = await tryOpen(e, pw);
    if (html) { document.open(); document.write(html); document.close(); return; }
  }
  err.textContent = "Password salah. Coba lagi.";
  btn.disabled = false; btn.textContent = "Buka dashboard";
  document.getElementById("pw").select();
});
</script>
</body>
</html>
