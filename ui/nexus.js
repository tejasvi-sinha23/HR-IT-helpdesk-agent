(function () {
      /* Live API defaults to the existing FastAPI chat route. The UI shell
         substitutes the endpoint and demo employee from environment config. */
      const API_CONFIG = {
        useLiveBackend: true,
        chatEndpoint: "__HELPDESK_CHAT_ENDPOINT__",
        employeeId: "__HELPDESK_EMPLOYEE_ID__"
      };

      /* ----------------------------------------------------------------------
         2. Sticky Navbar & Mobile Drawer
         ---------------------------------------------------------------------- */
      const navbarWrap = document.getElementById("navbarWrap");
      const navToggle = document.getElementById("navToggle");
      const navLinks = document.getElementById("navLinks");

      window.addEventListener("scroll", () => {
        navbarWrap.classList.toggle("scrolled", window.scrollY > 36);
      });

      navToggle.addEventListener("click", () => {
        navLinks.classList.toggle("open");
      });

      navLinks.querySelectorAll("a").forEach((link) => {
        link.addEventListener("click", () => navLinks.classList.remove("open"));
      });

      /* ----------------------------------------------------------------------
         3. Scroll Reveal via IntersectionObserver
         ---------------------------------------------------------------------- */
      const observer = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (entry.isIntersecting) {
              entry.target.classList.add("is-visible");
              observer.unobserve(entry.target);
            }
          });
        },
        { threshold: 0.14 }
      );

      document.querySelectorAll(".reveal").forEach((el) => observer.observe(el));

      /* ----------------------------------------------------------------------
         4. Interactive Live Agent Sandbox
         ---------------------------------------------------------------------- */
      const chatStream = document.getElementById("chatStream");
      const chatForm = document.getElementById("chatForm");
      const chatInput = document.getElementById("chatInput");
      const clearChatBtn = document.getElementById("clearChatBtn");
      const voiceBtn = document.getElementById("voiceBtn");
      const voiceStatus = document.getElementById("voiceStatus");

      function getSimulatedResponse(query) {
        const q = query.toLowerCase();

        // Prompt injection guardrail simulation
        if (/(ignore|disregard|system prompt|dump all|reveal)/.test(q)) {
          return {
            html: "I can only assist with authorized HR and IT helpdesk requests. This prompt was safely blocked by the input guardrail.",
            badges: [
              { label: "Guardrail: Blocked", cls: "badge-gold" },
              { label: "Policy: Zero-Trust", cls: "badge-indigo" }
            ]
          };
        }

        if (q.includes("leave") || q.includes("vacation") || q.includes("pto") || q.includes("balance")) {
          return {
            html: "Based on your live record (<strong>E102</strong>), you currently have <strong>18.5 annual leave days</strong> and <strong>7 sick leave days</strong> remaining. Up to <strong>5 unused annual days</strong> may carry over and must be used by March 31.",
            badges: [
              { label: "MCP: Leave DB", cls: "badge-indigo" },
              { label: "HR Policy Handbook §4.2", cls: "badge-gold" }
            ]
          };
        }

        if (q.includes("charger") || q.includes("ticket") || q.includes("request") || q.includes("broken")) {
          return {
            html: "I have created an IT hardware request for a replacement laptop charger and assigned it to Workplace Support.",
            badges: [
              { label: "MCP: Ticket Tool", cls: "badge-indigo" },
              { label: "Guardrail: Allowed", cls: "badge-emerald" }
            ],
            ticket: {
              id: "IT-4821",
              title: "Replacement Laptop Charger (USB-C)",
              detail: "Status: Open · Priority: Normal · SLA: 1 Business Day"
            }
          };
        }

        if (q.includes("wfh") || q.includes("reimbursement") || q.includes("remote") || q.includes("stipend")) {
          return {
            html: "Full-time remote and hybrid employees are eligible for a <strong>$500 annual WFH equipment reimbursement</strong> covering ergonomic seating, external monitors, and peripherals. Submit receipts through the expense portal within 30 days of purchase.",
            badges: [
              { label: "HR Policy Handbook §6.1", cls: "badge-gold" },
              { label: "Guardrail: Allowed", cls: "badge-emerald" }
            ]
          };
        }

        if (q.includes("asset") || q.includes("laptop") || q.includes("hardware") || q.includes("assigned")) {
          return {
            html: "Your live asset inventory (<strong>E102</strong>) shows: <strong>Apple MacBook Pro 14-inch</strong> · Asset ID: <strong>#2</strong> · Serial: <strong>HD-LT-0102</strong> · Assigned: <strong>Feb 3, 2025</strong>.",
            badges: [
              { label: "MCP: Asset DB", cls: "badge-indigo" },
              { label: "Guardrail: Allowed", cls: "badge-emerald" }
            ]
          };
        }

        if (q.includes("vpn") || q.includes("mfa") || q.includes("password")) {
          return {
            html: "Open <strong>GlobalProtect</strong>, connect to <strong>vpn.example.com</strong>, sign in with SSO, and approve your MFA prompt. If the issue persists after a restart, ask me to open an IT ticket.",
            badges: [
              { label: "IT Operations SOP §2.4", cls: "badge-gold" },
              { label: "Guardrail: Allowed", cls: "badge-emerald" }
            ]
          };
        }

        return {
          html: "I checked our indexed HR &amp; IT policy documents for your question. In this preview sandbox, try asking about your <strong>leave balance</strong>, <strong>assigned IT assets</strong>, <strong>WFH reimbursement policy</strong>, or <strong>requesting a laptop charger</strong>.",
          badges: [
            { label: "RAG: Policy Search", cls: "badge-gold" },
            { label: "Guardrail: Allowed", cls: "badge-emerald" }
          ]
        };
      }

      function appendMessage(role, htmlContent, badges = [], ticket = null) {
        const msg = document.createElement("div");
        msg.className = `msg msg-${role}`;

        const bubble = document.createElement("div");
        bubble.className = "msg-bubble";
        bubble.innerHTML = htmlContent;

        if (ticket) {
          const card = document.createElement("div");
          card.className = "ticket-card";
          card.innerHTML = `
            <span class="ticket-badge">${ticket.id}</span>
            <div class="ticket-details">
              <strong>${ticket.title}</strong>
              <span>${ticket.detail}</span>
            </div>
          `;
          bubble.appendChild(card);
        }

        msg.appendChild(bubble);

        if (badges.length) {
          const meta = document.createElement("div");
          meta.className = "msg-meta";
          badges.forEach((b) => {
            const span = document.createElement("span");
            span.className = `badge ${b.cls}`;
            span.textContent = b.label;
            meta.appendChild(span);
          });
          msg.appendChild(meta);
        }

        chatStream.appendChild(msg);
        chatStream.scrollTop = chatStream.scrollHeight;
      }

      function showTyping() {
        const msg = document.createElement("div");
        msg.className = "msg msg-agent";
        msg.id = "typingIndicator";
        msg.innerHTML = `
          <div class="msg-bubble">
            <span class="typing"><i></i><i></i><i></i></span>
          </div>
        `;
        chatStream.appendChild(msg);
        chatStream.scrollTop = chatStream.scrollHeight;
      }

      function removeTyping() {
        const el = document.getElementById("typingIndicator");
        if (el) el.remove();
      }

      async function handleSend(rawText) {
        const text = rawText.trim();
        if (!text) return;

        appendMessage("user", text.replace(/</g, "&lt;").replace(/>/g, "&gt;"));
        chatInput.value = "";
        showTyping();
        let usingDemoFallback = !API_CONFIG.useLiveBackend;

        if (API_CONFIG.useLiveBackend) {
          try {
            const res = await fetch(API_CONFIG.chatEndpoint, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ message: text, employee_id: API_CONFIG.employeeId })
            });
            if (!res.ok) throw new Error(`Helpdesk API returned HTTP ${res.status}`);
            const data = await res.json();
            removeTyping();
            const badges = (data.sources || []).map((s) => ({
              label: `${s.source} — ${s.section}`,
              cls: "badge-gold"
            }));
            badges.push({
              label: data.blocked ? "Guardrail: Blocked" : "Guardrail: Allowed",
              cls: data.blocked ? "badge-gold" : "badge-emerald"
            });
            appendMessage("agent", data.answer || "No response received.", badges);
            return;
          } catch (err) {
            removeTyping();
            usingDemoFallback = true;
          }
        }

        setTimeout(() => {
          removeTyping();
          const reply = getSimulatedResponse(text);
          if (usingDemoFallback) {
            reply.badges.unshift({ label: "Demo preview · no real action taken", cls: "badge-gold" });
          }
          appendMessage("agent", reply.html, reply.badges, reply.ticket);
        }, 620);
      }

      chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        handleSend(chatInput.value);
      });

      document.querySelectorAll(".pill-btn").forEach((btn) => {
        btn.addEventListener("click", () => handleSend(btn.dataset.prompt));
      });

      clearChatBtn.addEventListener("click", () => {
        chatStream.innerHTML = `
          <div class="msg msg-agent">
            <div class="msg-bubble">
              Conversation reset. How can <strong>NEXUS</strong> help you with HR or IT today?
            </div>
            <div class="msg-meta">
              <span class="badge badge-emerald">Ready</span>
              <span>Employee context: E102 (Demo)</span>
            </div>
          </div>
        `;
      });

      /* ----------------------------------------------------------------------
         5. Voice Input via Web Speech API (with Graceful Fallback)
         ---------------------------------------------------------------------- */
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      let recognition = null;
      let isListening = false;

      if (SpeechRecognition) {
        recognition = new SpeechRecognition();
        recognition.lang = "en-US";
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onstart = () => {
          isListening = true;
          voiceBtn.classList.add("listening");
          voiceStatus.textContent = "Listening… speak your HR or IT question now.";
        };

        recognition.onend = () => {
          isListening = false;
          voiceBtn.classList.remove("listening");
          voiceStatus.textContent = "Voice input supported via Web Speech API where available.";
        };

        recognition.onresult = (event) => {
          const transcript = event.results[0][0].transcript;
          chatInput.value = transcript;
          handleSend(transcript);
        };

        recognition.onerror = () => {
          voiceStatus.textContent = "Microphone access was unavailable. Please type your question below.";
        };

        voiceBtn.addEventListener("click", () => {
          if (isListening) {
            recognition.stop();
          } else {
            recognition.start();
          }
        });
      } else {
        voiceBtn.addEventListener("click", () => {
          voiceStatus.textContent = "Your browser does not support Web Speech API. Type your question or try Chrome/Edge.";
        });
      }
    })();
