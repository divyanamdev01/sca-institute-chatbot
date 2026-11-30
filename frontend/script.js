
const chatToggle = document.getElementById("chat-toggle");
const chatWindow = document.getElementById("chat-window");
const closeChat = document.getElementById("close-chat");

const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const micBtn = document.getElementById("mic-btn");
const chatMessages = document.getElementById("chat-messages");

// Chat usage limit
const MAX_QUESTIONS = 10;
const CHAT_COUNT_KEY = "sca_chat_count";
let chatCount = 0;

let isSending = false;

// Open / Close chat
chatToggle.addEventListener("click", function () {
    chatWindow.style.display =
        chatWindow.style.display === "flex" ? "none" : "flex";
});

closeChat.addEventListener("click", function () {
    chatWindow.style.display = "none";
});

// HTML escape
function escapeHTML(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

// Format bot response
function formatBotResponse(text) {
    const lines = text.replace(/\r\n/g, "\n").split("\n");

    let result = [];
    let listItems = [];

    function formatInline(text) {
        return escapeHTML(text).replace(
            /\*\*(.*?)\*\*/g,
            "<strong>$1</strong>"
        );
    }

    function closeList() {
        if (listItems.length > 0) {
            result.push(
                "<ul>" +
                listItems.map(item =>
                    `<li>${formatInline(item)}</li>`
                ).join("") +
                "</ul>"
            );
            listItems = [];
        }
    }

    for (const line of lines) {
        const trimmed = line.trim();

        if (!trimmed) {
            closeList();
            continue;
        }

        const bullet = trimmed.match(/^[-*•]\s+(.+)/);

        if (bullet) {
            listItems.push(bullet[1]);
            continue;
        }

        closeList();

        if (trimmed.startsWith("### ")) {
            result.push(`<h3>${formatInline(trimmed.slice(4))}</h3>`);
        } else if (trimmed.startsWith("## ")) {
            result.push(`<h3>${formatInline(trimmed.slice(3))}</h3>`);
        } else if (trimmed.startsWith("# ")) {
            result.push(`<h3>${formatInline(trimmed.slice(2))}</h3>`);
        } else {
            result.push(`<p>${formatInline(trimmed)}</p>`);
        }
    }

    closeList();
    return result.join("");
}

// Send message
async function sendMessage() {
    const message = userInput.value.trim();

    if (message === "" || isSending) return;

    if (chatCount >= MAX_QUESTIONS) {
        const limitMessage = document.createElement("div");
        limitMessage.classList.add("bot-message");
        limitMessage.textContent =
            "You have reached the maximum limit of 10 questions.";
        chatMessages.appendChild(limitMessage);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return;
    }

    isSending = true;
    sendBtn.disabled = true;

    const messageDiv = document.createElement("div");
    messageDiv.classList.add("user-message");
    messageDiv.textContent = message;
    chatMessages.appendChild(messageDiv);

    userInput.value = "";
    chatMessages.scrollTop = chatMessages.scrollHeight;

    const thinkingMessage = document.createElement("div");
    thinkingMessage.classList.add("thinking-message");
    thinkingMessage.textContent = "Thinking...";
    chatMessages.appendChild(thinkingMessage);

    try {
        const response = await fetch(
            "https://sca-institute-chatbot-2.onrender.com/chat",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: message
                })
            }
        );

        if (!response.ok) {
            throw new Error("Server error: " + response.status);
        }

        const data = await response.json();

        thinkingMessage.remove();

        chatCount++;
        localStorage.setItem(CHAT_COUNT_KEY, chatCount);

        const botMessage = document.createElement("div");
        botMessage.classList.add("bot-message");
        botMessage.innerHTML = formatBotResponse(
            data.answer || "Sorry, no response received."
        );

        chatMessages.appendChild(botMessage);

        if (chatCount >= MAX_QUESTIONS) {
            const limitMessage = document.createElement("div");
            limitMessage.classList.add("bot-message");
            limitMessage.textContent =
                "You have reached your maximum limit of 10 questions.";
            chatMessages.appendChild(limitMessage);
        }

        chatMessages.scrollTop = chatMessages.scrollHeight;

    } catch (error) {
        console.error("Error:", error);
        thinkingMessage.remove();

        const errorMessage = document.createElement("div");
        errorMessage.classList.add("bot-message");
        errorMessage.textContent =
            "Sorry, something went wrong. Please try again.";

        chatMessages.appendChild(errorMessage);

    } finally {
        isSending = false;
        sendBtn.disabled = false;
    }
}

// Send button
sendBtn.addEventListener("click", sendMessage);

// Enter key
userInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        event.preventDefault();
        sendMessage();
    }
});

// Suggested questions
function sendSuggestion(question) {
    const suggestions = document.querySelector(".suggested-questions");

    if (suggestions) {
        suggestions.style.display = "none";
    }

    userInput.value = question;
    sendMessage();
}

// Voice input
const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

if (SpeechRecognition) {
    const recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = true;

    let finalTranscript = "";

    micBtn.addEventListener("click", function () {
        if (micBtn.classList.contains("listening")) {
            recognition.stop();
        } else {
            finalTranscript = "";
            recognition.lang = "en-IN";
            recognition.start();
        }
    });

    recognition.onstart = function () {
        micBtn.classList.add("listening");
        micBtn.textContent = "■";
        micBtn.title = "Stop recording";
    };

    recognition.onresult = function (event) {
        let interimTranscript = "";

        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;

            if (event.results[i].isFinal) {
                finalTranscript += transcript + " ";
            } else {
                interimTranscript += transcript;
            }
        }

        userInput.value = finalTranscript + interimTranscript;
    };

    recognition.onerror = function (event) {
        console.error("Voice recognition error:", event.error);

        if (event.error === "not-allowed") {
            alert("Please allow microphone access in your browser.");
        } else if (event.error !== "no-speech" && event.error !== "aborted") {
            alert("Voice recognition failed. Please try again.");
        }
    };

    recognition.onend = function () {
        micBtn.classList.remove("listening");
        micBtn.textContent = "🎤";
        micBtn.title = "Speak";
    };

} else {
    micBtn.disabled = true;
    micBtn.title = "Voice recognition is not supported in this browser.";
    alert("Voice input is not supported in this browser. Please use Chrome or Edge.");
}



