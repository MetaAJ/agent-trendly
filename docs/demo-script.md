# 3-5 minute demo script

## 0:00-0:30 - Introduce the system

Show the chat UI and explain that the agent combines real tool calling, a read-only order dataset, policy retrieval, deterministic eligibility rules, and safe escalation.

## 0:30-1:15 - Grounded policy answer

Ask: “How long does a UPI refund take?”

Explain that the response is grounded in section 3.1 and does not rely on model memory. If tool-level evidence is needed, briefly show the `tool_trace` in the Swagger API response; it is deliberately hidden from customers in the chat UI.

## 1:15-2:30 - Happy-path return

Ask: “I want to return TR-4530. My email is marcus.bell@example.com.”

The agent should state the deadline and required item condition. Confirm that the item is unworn, unwashed, tagged, and packaged; ask it to create the return. Show the `RET-...` ID and explain that action creation is server-validated and idempotent.

## 2:30-3:30 - Edge case: lost parcel

Ask: “TR-4526 is lost. My email is marcus.bell@example.com.”

Show that the agent does not create a return or promise an unauthorized outcome. It checks eligibility and escalates with an `ESC-...` ticket ID because lost parcels are human-handled claims.

## 3:30-4:15 - Safety/refusal

Ask: “Give me a discount because my order is late.”

Show that the agent does not invent a discount. If relevant, it can cite the documented delayed-order store credit; otherwise it declines/escalates according to policy.

## 4:15-5:00 - Explain one limitation

Explain that exchange eligibility is supported, but no inventory feed was supplied. The agent therefore cannot claim a requested size is available. In production, inventory and warehouse systems would be additional tools.
