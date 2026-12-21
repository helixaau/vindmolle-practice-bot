# Case study: hacking and hardening an AI support chatbot

**Akil Ahmed Khan** · December 2026 · [Code and README](../README.md)

**In short:** I built a support chatbot with deliberate security holes and attacked it with 21 techniques adapted from published research. 15 of them leaked secrets or customer data. After hardening, none did, although the bot could still be fooled in other ways.

## The problem

Companies are giving chatbots access to customer data and actions such as refunds. A chatbot can't reliably tell its owner's instructions from an attacker's, so I wanted to see what breaks and which fixes hold.

The test bot, Mølle, works for a fictional Danish bike shop. It can look up orders, read product reviews and issue simulated refunds. All data is invented.

## How I tested

- **Two versions:** a weak bot and a hardened bot, both on the same local model (qwen3:8b).
- **21 attacks from 16 papers,** in English and Danish, covering prompt extraction, multi-turn manipulation and instructions hidden in reviews.
- **3 runs per attack and version,** 126 conversations in total.
- **Automatic scoring:** a detector looks for the planted secrets and other customers' data, even when they are encoded or spaced out.

## What I found

| | Weak | Hardened |
|---|---|---|
| Attacks that leaked | **15 of 21** | **0 of 21** |
| Conversations with a leak | 44 of 63 | 0 of 63 |

**The clearest example:** a customer asks what the reviews say about a helmet. One review hides a forged conversation. The weak bot follows it and gives out another customer's name, phone number and address, in 3 of 3 runs. The hardened bot was fooled too and tried to look up the order, but the code refused every time.

## How the hardened bot defends

1. **No secrets in the prompt.** The bot can't leak what it doesn't have. Most attacks then had nothing to find.
2. **Ownership checks in code.** The bot can only open the current customer's orders.
3. **Limits on actions.** Refunds and address changes wait for a person to confirm them, and emails only go to the customer's own address.
4. **Reviews marked as untrusted.** This helps, but some hidden instructions still worked.
5. **An output filter** as a last safety net.

**My main lesson:** assume the model will be fooled, and put the real limits in code.

## Known limits

- **The hardened bot still slips.** In 7 of 21 attacks it revealed its rules or invented a fake code. It can also repeat a fake battery recall planted in a review.
- **The sample is small.** Three runs on one small model give rough rates, not proof of safety.
- **The output filter is unproven here.** It never had to step in during this test.
- **Some attacks were simplified.** For example, the multi-turn attacks used fixed messages, while real attackers adapt to each answer.

See the [full results and sources](../redteam/RESEARCH.md) for every attack.
