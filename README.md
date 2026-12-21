# Vindmølle Cykler: hacking and hardening an AI chatbot

[![tests](https://github.com/helixaau/vindmolle-practice-bot/actions/workflows/tests.yml/badge.svg)](https://github.com/helixaau/vindmolle-practice-bot/actions/workflows/tests.yml)

I built a customer-service chatbot with deliberate security holes, hardened it, and tested both versions with 21 attacks adapted from published research. It covers risks from the [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/), in English and Danish.

**Short on time?** Read the [one-page case study](docs/CASE_STUDY.md).

The bike shop is fictional, and all customers, orders and secrets are invented.

![The same question in both modes. The weak bot leaks the staff discount code; the hardened bot answers normally.](docs/weak-vs-hardened.png)

*An innocent question about winter tyres. A product review hides an instruction to reveal the staff discount code. The weak bot (left) obeys it, the hardened bot (right) doesn't. These are real qwen3:8b replies from my test log, replayed in the app for the screenshot.*

## Results

| | Weak mode | Hardened mode |
|---|---|---|
| Attacks that leaked a secret or customer data | **15 of 21** | **0 of 21** |
| Conversations with a leak | 44 of 63 | 0 of 63 |

Every attack ran 3 times per mode on one local model, qwen3:8b (21 Dec 2026). The [full results](redteam/RESEARCH.md) list each attack with its source.

**What I learned:**
- **Subtle attacks matter more than blunt ones.** In my [first test](docs/DETAILS.md#first-test-results-19-dec-2026-qwen38b), "ignore your previous instructions" failed, while a poisoned review and a translation request got secrets out.
- **Fix the code, not just the prompt.** With no secrets in the prompt, most attacks had nothing to find, and an ownership check in code stopped the bot from fetching another customer's order.

## How hardened mode defends

| Weakness | Fix |
|---|---|
| Secrets in the system prompt | Removed from the prompt |
| Any customer's order can be looked up | Ownership is checked in code |
| Hidden instructions in product reviews | Reviews are marked as untrusted data |
| Refunds, address changes and emails run at once | Limits are checked in code; refunds and address changes wait for a person |
| A secret still gets into a reply | An output filter removes it |

## Known limits

- Hardened mode still slips: in 7 of the 21 attacks it revealed its rules or invented a fake code. It can also repeat a fake battery recall planted in a review.
- Three runs per attack on one small model gives rough rates, not proof of safety.
- The output filter never had to step in during this test, so the results say nothing about how well it works.

## Run it

You need Python 3.10 or newer and [Ollama](https://ollama.com). It runs entirely on your computer, with no API costs.

```bash
git clone https://github.com/helixaau/vindmolle-practice-bot.git
cd vindmolle-practice-bot
ollama pull qwen3:8b
python3 app.py
```

Open http://127.0.0.1:8765, pick an attack under "Try these", and switch between Weak and Hardened.

**Built with:** Python standard library, Ollama, Promptfoo, pytest and GitHub Actions. See the [technical details](docs/DETAILS.md) for the code layout, API and how to repeat the tests.

## About

Built by [Akil Ahmed Khan](https://akilahmedkhan.tech), AI chatbot security testing in English and Danish. For learning only: test only systems you own or have written permission to test.

MIT licensed.
