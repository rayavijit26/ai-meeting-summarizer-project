// ----------------------------
// GLOBAL VARIABLES
// ----------------------------
let meetings = [];
let selectedTranscript = "";

const meetingList = document.getElementById("list"); 
const chatBox = document.getElementById("chat-box");
const chatInput = document.getElementById("chat-input");
const sendBtn = document.getElementById("send-btn");
const suggestions = document.getElementById("suggestions");


// Suggested question list (AI helper)
const suggestionOptions = [
    "Summarize in 2 lines",
    "Give key action items",
    "Mark important points",
    "Translate summary to Hindi",
    "What was discussed?"
];


// ----------------------------
// LOAD MEETING DATA FROM BACKEND
// ----------------------------
async function loadData() {
    try {
        const res = await fetch("http://127.0.0.1:5000/data");
        meetings = await res.json();

        meetingList.innerHTML = "";

        meetings.forEach((m, index) => {
            meetingList.innerHTML += `
                <div class="card">
                    <div class="timestamp"><strong>📅 ${m.timestamp}</strong></div>
                    <div class="summary">${m.summary}</div>
                    <button class="chat-btn" data-index="${index}">Chat with AI</button>
                </div>
            `;
        });

    } catch (err) {
        meetingList.innerHTML = "<div style='color:red;'>Failed to load data</div>";
    }
}

loadData();


// ----------------------------
// GLOBAL CLICK HANDLER
// ----------------------------
document.addEventListener("click", (e) => {

    // Open Chat
    if (e.target.classList.contains("chat-btn")) {
        const index = e.target.dataset.index;
        openChat(index);
    }

    // Auto-fill suggestion
    if (e.target.classList.contains("suggestion-chip")) {
        chatInput.value = e.target.innerText;
        sendMessage();
    }
});


// ----------------------------
// OPEN CHAT WINDOW
// ----------------------------
function openChat(index) {
    const meeting = meetings[index];

    // FIX: Ensure transcript exists
    selectedTranscript = meeting.transcript || "";

    if (!selectedTranscript.trim()) {
        alert("⚠ No transcript available for this meeting.");
        return;
    }

    console.log("Loaded transcript:", selectedTranscript);

    chatBox.innerHTML = `
        <div class="ai-bubble">How can I help you with this meeting?</div>
    `;

    chatInput.disabled = false;
    sendBtn.disabled = false;
    chatInput.placeholder = "Ask anything about this meeting...";
    chatInput.focus();

    suggestions.classList.remove("hidden");
    suggestions.innerHTML = "";

    suggestionOptions.forEach(text => {
        suggestions.innerHTML += `<div class="suggestion-chip">${text}</div>`;
    });
}


// ----------------------------
// SEND QUESTION TO BACKEND
// ----------------------------
sendBtn.onclick = () => sendMessage();

async function sendMessage() {
    const question = chatInput.value.trim();

    if (!question) return;
    if (!selectedTranscript) {
        alert("⚠ No transcript available. Please choose a valid meeting.");
        return;
    }

    // User message bubble
    chatBox.innerHTML += `
        <div class="user-bubble">${question}</div>
    `;
    chatInput.value = "";
    autoScroll();

    // Typing bubble
    const typingId = "typing-" + Date.now();
    chatBox.innerHTML += `
        <div id="${typingId}" class="ai-bubble">Typing...</div>
    `;
    autoScroll();

    try {
        // SEND to backend
        const res = await fetch("http://127.0.0.1:5000/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                transcript: selectedTranscript,
                question: question
            })
        });

        const data = await res.json();
        const answer = data.answer || "⚠ Could not get a valid response.";

        // Replace typing with actual reply
        document.getElementById(typingId).outerHTML =
            `<div class="ai-bubble">${answer}</div>`;

    } catch (e) {
        document.getElementById(typingId).outerHTML =
            `<div class="ai-bubble">⚠ Error connecting to server.</div>`;
    }

    autoScroll();
}


// ----------------------------
// AUTO SCROLL CHAT
// ----------------------------
function autoScroll() {
    chatBox.scrollTop = chatBox.scrollHeight;
}
