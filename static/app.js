let history = [];

const add = (tag, text, parent, cls) => {
    const e = document.createElement(tag);
    e.textContent = text;
    e.className = cls || "";
    parent.appendChild(e);

    return e;
};

// Suggested Questions
for (const [title, s] of [
    ["Fixed Deposits", "What is the minimum FD amount?"],
    ["UPI & Refunds", "When is a failed UPI payment reversed?"],
    ["Credit Cards", "What cashback does the Neo card give?"],
    ["Savings", "Is there a minimum balance?"],
    ["Personal Loans", "What are the loan foreclosure charges?"],
    ["KYC & Security", "Which documents are accepted for KYC?"]
]) {
    const b = add("button", "", cards);

    add("b", title, b);
    add("span", s, b);

    b.onclick = () => {
        q.value = s;
        f.requestSubmit();
    };
}

// Chat Form Submission
f.onsubmit = async (ev) => {
    ev.preventDefault();

    const question = q.value.trim();

    if (!question || send.disabled) {
        return;
    }

    cards.style.display = "none";

    add("div", question, chat, "msg you");

    q.value = "";
    send.disabled = true;

    const box = add(
        "div",
        "Searching the documents...",
        chat,
        "msg"
    );

    main.scrollTop = main.scrollHeight;

    try {
        const r = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                question,
                history: history.slice(-3)
            })
        });

        const d = await r.json();

        if (!r.ok) {
            throw new Error(
                typeof d.detail === "string"
                    ? d.detail
                    : "Invalid question"
            );
        }

        box.textContent = d.answer;

        history.push({
            question,
            answer: d.answer
        });

        const missing = d.answer.includes("couldn't find this");

        add("div", "", box);

        add(
            "span",
            missing
                ? "Not in knowledge base"
                : d.sources.length
                    ? `Based on ${d.sources.length} source(s)`
                    : "No source cited",
            box,
            missing || !d.sources.length
                ? "badge none"
                : "badge"
        );

        // Display Sources
        for (const s of d.sources) {
            const det = add("details", "", box);

            add(
                "summary",
                `[${s.id}] ${s.document} · page ${s.page} · ${s.section}`,
                det
            );

            add("div", s.text, det);
        }

    } catch (e) {
        box.textContent = e.message;
    }

    send.disabled = false;

    main.scrollTop = box.offsetTop - main.offsetTop;

    q.focus();
};