
const chatToggle = document.getElementById("chat-toggle");
const chatWindow = document.getElementById("chat-window");
const closeChat = document.getElementById("close-chat");

const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const chatMessages = document.getElementById("chat-messages");

// Open chat
// Toggle chat window
chatToggle.addEventListener("click", function () {
    if (chatWindow.style.display === "flex") {
        chatWindow.style.display = "none";
    } else {
        chatWindow.style.display = "flex";
    }
});

// Close chat
closeChat.addEventListener("click", function () {
    chatWindow.style.display = "none";
});

// Simple Markdown formatter

function escapeHTML(text) {
    return text
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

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
            result.push("<ul>" + listItems.map(
                item => `<li>${formatInline(item)}</li>`
            ).join("") + "</ul>");

            listItems = [];
        }
    }

    for (const line of lines) {
        const trimmed = line.trim();

        // Ignore empty lines
        if (!trimmed) {
            closeList();
            continue;
        }

        // Bullet points
        const bullet = trimmed.match(/^[-*•]\s+(.+)/);

        if (bullet) {
            listItems.push(bullet[1]);
            continue;
        }

        closeList();

        // Headings
        if (trimmed.startsWith("### ")) {
            result.push(`<h3>${formatInline(trimmed.slice(4))}</h3>`);
        }
        else if (trimmed.startsWith("## ")) {
            result.push(`<h3>${formatInline(trimmed.slice(3))}</h3>`);
        }
        else if (trimmed.startsWith("# ")) {
            result.push(`<h3>${formatInline(trimmed.slice(2))}</h3>`);
        }
        else {
            result.push(`<p>${formatInline(trimmed)}</p>`);
        }
    }

    closeList();

    return result.join("");
}


// Send message
async function sendMessage() {
    const message = userInput.value.trim();

    if (message === "") return;

    // User message
    const messageDiv = document.createElement("div");
    messageDiv.classList.add("user-message");
    messageDiv.textContent = message;

    chatMessages.appendChild(messageDiv);

    userInput.value = "";
    chatMessages.scrollTop = chatMessages.scrollHeight;

    // Thinking indicator
    const thinkingMessage = document.createElement("div");
    thinkingMessage.classList.add("thinking-message");
    thinkingMessage.textContent = "Thinking...";

    chatMessages.appendChild(thinkingMessage);

    try {
        const response = await fetch("https://sca-institute-chatbot-2.onrender.com/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question: message
            })
        });

        if (!response.ok) {
            throw new Error("Server error: " + response.status);
        }

        const data = await response.json();

        thinkingMessage.remove();

        // Bot response
        const botMessage = document.createElement("div");
        botMessage.classList.add("bot-message");

        botMessage.innerHTML = formatBotResponse(
            data.answer || "Sorry, no response received."
        );

        chatMessages.appendChild(botMessage);
        chatMessages.scrollTop = chatMessages.scrollHeight;

    } catch (error) {
        console.error("Error:", error);

        thinkingMessage.remove();

        const errorMessage = document.createElement("div");
        errorMessage.classList.add("bot-message");
        errorMessage.textContent =
            "Sorry, something went wrong. Please try again.";

        chatMessages.appendChild(errorMessage);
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

function sendSuggestion(question) {
    document.querySelector(".suggested-questions").style.display = "none";

    document.getElementById("user-input").value = question;
    sendMessage();
}


