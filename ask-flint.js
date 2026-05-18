const AGENTMAIL_KEY = "am_us_e964cb9c01e691722de554350d50e985c40a930381f5dc0ca58c812dfcd35fe4";
const FLINT_INBOX = "flintace@agentmail.to";
const ACE_EMAIL = "Ace@shieldpesttn.com";
const ANTHROPIC_KEY = ""; // Will add after deploy

const FORM_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ask Flint — Shield Pest Appalachia</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0f0f0f;color:#f0f0f0;min-height:100vh;padding:24px 20px}
.header{text-align:center;padding:20px 0 32px}
.header h1{font-size:26px;font-weight:700}
.header p{color:#888;margin-top:6px;font-size:14px}
.card{background:#1a1a1a;border:1px solid #2a2a2a;border-radius:12px;padding:24px;max-width:480px;margin:0 auto 16px}
label{display:block;font-size:14px;color:#ccc;margin-bottom:8px;font-weight:500}
input,textarea,select{width:100%;background:#111;border:1px solid #333;border-radius:8px;padding:12px 14px;color:#f0f0f0;font-size:16px;outline:none;font-family:inherit}
textarea{resize:vertical;min-height:120px}
input:focus,textarea:focus{border-color:#555}
.field{margin-bottom:18px}
.tags{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
.tag{background:#222;border:1px solid #333;border-radius:20px;padding:6px 14px;font-size:13px;cursor:pointer;color:#aaa}
.tag.on{background:#f0f0f0;color:#0f0f0f;border-color:#f0f0f0}
.btn{width:100%;max-width:480px;margin:8px auto 0;display:block;background:#f0f0f0;color:#0f0f0f;border:none;border-radius:10px;padding:16px;font-size:16px;font-weight:700;cursor:pointer}
.note{color:#555;font-size:12px;margin-top:10px;text-align:center}
</style>
</head>
<body>
<div class="header"><h1>Ask Flint</h1><p>Shield Pest Appalachia — Operations Assistant</p></div>
<form method="POST" action="/ask">
<div class="card">
<div class="field"><label>Your name</label><input type="text" name="name" value="Kyndal" required></div>
<div class="field"><label>Your email (Flint replies here)</label><input type="email" name="email" placeholder="your@email.com" required></div>
<div class="field">
<label>Category</label>
<div class="tags" id="tags">
<span class="tag" onclick="pick(this,'Collections')">Collections</span>
<span class="tag" onclick="pick(this,'Customer message')">Customer message</span>
<span class="tag" onclick="pick(this,'Scheduling')">Scheduling</span>
<span class="tag" onclick="pick(this,'WDI / report')">WDI / report</span>
<span class="tag" onclick="pick(this,'Difficult customer')">Difficult customer</span>
<span class="tag" onclick="pick(this,'Other')">Other</span>
</div>
<input type="hidden" name="category" id="cat">
</div>
<div class="field"><label>Question or situation</label><textarea name="question" placeholder="Describe what you need..." required></textarea></div>
<div class="field"><label>Copy Ace?</label><select name="copy_ace"><option value="no">No — just reply to me</option><option value="yes">Yes — copy Ace</option></select></div>
</div>
<button type="submit" class="btn">Send to Flint</button>
<p class="note">Flint replies to your email. Usually within minutes.</p>
</form>
<script>function pick(el,v){document.querySelectorAll('.tag').forEach(t=>t.classList.remove('on'));el.classList.add('on');document.getElementById('cat').value=v}</script>
</body></html>`;

const SUCCESS_HTML = `<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>Flint — Sent</title>
<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0f0f0f;color:#f0f0f0;min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:20px}h2{font-size:24px;margin-bottom:10px}p{color:#888;font-size:15px;line-height:1.6}.check{font-size:48px;margin-bottom:16px}</style>
</head>
<body><div><div class="check">&#10003;</div><h2>Flint has your question.</h2><p>Check your email — a response is on the way.<br>You can close this tab.</p></div></body></html>`;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "GET") {
      return new Response(FORM_HTML, {headers: {"Content-Type": "text/html"}});
    }

    if (request.method === "POST" && url.pathname === "/ask") {
      const formData = await request.formData();
      const name = formData.get("name") || "Kyndal";
      const email = formData.get("email") || "";
      const category = formData.get("category") || "General";
      const question = formData.get("question") || "";
      const copyAce = formData.get("copy_ace") === "yes";

      // Generate response via Claude
      let response = "Got it. I'll look into this and get back to you shortly.";
      try {
        const aiResp = await fetch("https://api.anthropic.com/v1/messages", {
          method: "POST",
          headers: {
            "x-api-key": env.ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
          },
          body: JSON.stringify({
            model: "claude-haiku-4-5-20251001",
            max_tokens: 400,
            system: "You are Flint, AI operations manager for Shield Pest Appalachia (East Tennessee pest control). Helping Kyndal, the CSR who handles collections and assists Ace Aceves (owner). Be direct, warm, practical. Short answers. Services: general pest, termite, WDI, rodent. Tools: GorillaDesk, CompanyCam, Valor Pay.",
            messages: [{role: "user", content: `Category: ${category}\n\nKyndal asks: ${question}`}]
          })
        });
        const aiData = await aiResp.json();
        response = aiData.content?.[0]?.text || response;
      } catch(e) {}

      // Send email via AgentMail
      const toList = [email];
      if (copyAce) toList.push(ACE_EMAIL);

      try {
        await fetch(`https://api.agentmail.to/v0/inboxes/${FLINT_INBOX}/messages`, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${env.AGENTMAIL_KEY}`,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            to: toList,
            subject: `Flint — Re: ${category}`,
            text: `Hi ${name},\n\n${response}\n\n---\nFlint | Shield Pest Appalachia\nflintace@agentmail.to`
          })
        });
      } catch(e) {}

      return new Response(SUCCESS_HTML, {headers: {"Content-Type": "text/html"}});
    }

    return new Response("Not found", {status: 404});
  }
};
