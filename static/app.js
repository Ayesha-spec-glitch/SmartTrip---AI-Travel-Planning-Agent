const chat = document.getElementById("chat");
const form = document.getElementById("chatForm");
const input = document.getElementById("message");
const sendButton = document.getElementById("sendButton");
const notice = document.getElementById("notice");
let threadId = localStorage.getItem("smarttrip_thread_id") || crypto.randomUUID();

function addMessage(text, who) {
  const row = document.createElement("div");
  row.className = `message-row ${who}`;
  if (who === "bot") {
    const avatar = document.createElement("div");
    avatar.className = "bot-avatar";
    avatar.textContent = "✦";
    row.appendChild(avatar);
  }
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  // Render a small safe Markdown subset; text is escaped before formatting.
  bubble.innerHTML = renderMarkdown(text);
  row.appendChild(bubble);
  chat.appendChild(row);
  chat.scrollTop = chat.scrollHeight;
}

function escapeHtml(value) {
  return value.replace(/[&<>"']/g, ch => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#039;"
  }[ch]));
}
function renderMarkdown(text) {
  let safe = escapeHtml(String(text || ""));
  safe = safe.replace(/^### (.*)$/gm, "<h3>$1</h3>")
             .replace(/^## (.*)$/gm, "<h2>$1</h2>")
             .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
             .replace(/^\s*[-*] (.*)$/gm, "<li>$1</li>")
             .replace(/(?:<li>.*<\/li>\n?)+/gs, m => `<ul>${m}</ul>`)
             .replace(/\n/g, "<br>");
  return safe;
}
function showTyping() {
  const el = document.createElement("div");
  el.className = "typing";
  el.id = "typing";
  el.textContent = "SmartTrip is thinking and checking travel information…";
  chat.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
}
function removeTyping() {
  document.getElementById("typing")?.remove();
}

async function sendMessage(text) {
  if (!text.trim()) return;
  addMessage(text, "user");
  input.value = "";
  sendButton.disabled = true;
  showTyping();
  try {
    const response = await fetch("/api/plan", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({message:text, thread_id:threadId})
    });
    const data = await response.json();
    removeTyping();
    if (!response.ok) throw new Error(data.error || "Request failed");
    threadId = data.thread_id;
    localStorage.setItem("smarttrip_thread_id", threadId);
    addMessage(data.reply, "bot");
    if (data.notice) notice.textContent = data.notice;
    else notice.textContent = "AI-generated plans and price estimates should be verified before travel.";
  } catch (error) {
    removeTyping();
    addMessage("Sorry, I couldn't complete that request. " + error.message, "bot");
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}
form.addEventListener("submit", event => {
  event.preventDefault();
  sendMessage(input.value);
});
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});
document.getElementById("newChat").addEventListener("click", async () => {
  try {
    const response = await fetch("/api/new-chat", {method:"POST"});
    const data = await response.json();
    threadId = data.thread_id;
    localStorage.setItem("smarttrip_thread_id", threadId);
    chat.innerHTML = "";
    addMessage("New trip started. Tell me where you'd like to go!", "bot");
  } catch {
    threadId = crypto.randomUUID();
    localStorage.setItem("smarttrip_thread_id", threadId);
    chat.innerHTML = "";
  }
});
