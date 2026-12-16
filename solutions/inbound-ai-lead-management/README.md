# Inbound AI Lead Management

**An AI-assisted enquiry workflow by OmniEngine AI Studio**

Turn incoming WhatsApp enquiries into structured lead records, generate a context-aware first response, and notify your team—without manually copying every enquiry into a spreadsheet.

> **Implementation status:** This page documents the current workflow design and setup requirements. Live end-to-end operation depends on the client's Meta, OpenAI, Google Sheets, Gmail, and n8n configuration. Do not treat this page as proof of a completed client deployment or verified production service.

## The business problem

When enquiries arrive on WhatsApp, teams can spend time reading messages, identifying what the customer needs, recording details, replying, and notifying the right person. Manual handling can make it harder to keep lead information organized and respond consistently.

## What this workflow is designed to do

1. Receive an inbound WhatsApp webhook event.
2. Normalize the message and sender details.
3. Prepare a structured request for an AI model.
4. Extract enquiry intent and useful lead information.
5. Append the structured lead record to Google Sheets.
6. Send an AI-assisted WhatsApp response.
7. Email an internal lead notification to the business team.

## Workflow architecture

```mermaid
flowchart TD
    A[WhatsApp inbound webhook] --> B[Normalize incoming message]
    B --> C[Prepare AI request]
    C --> D[AI enquiry understanding]
    D --> E[Parse response and build lead row]
    E --> F[Append lead to Google Sheets]
    F --> G[Send WhatsApp reply]
    G --> H[Send internal email notification]
```

## Lead information captured

The workflow is designed around an 18-column lead record:

| Field | Purpose |
|---|---|
| Lead ID | Reference for the enquiry event |
| Created At | Time the lead record was created |
| Customer Name | Sender name, when available |
| WhatsApp Number | Sender's WhatsApp identifier |
| City | Location extracted from the enquiry |
| Preferred Language | Language for communication |
| Industry | Business category or enquiry context |
| Intent | What the customer is asking about |
| Requirement | Product, service, or need |
| Budget | Budget details, if shared |
| Timeline | Expected decision or action timeframe |
| Lead Status | Initial lead qualification status |
| Needs Human | Indicates when a team member should review |
| Conversation Summary | Short summary of the enquiry |
| Last Message ID | Message reference |
| Opt-in / Communication Preference | Consent and communication preference record |
| Next Follow-up | Follow-up planning field |
| Follow-up Sent | Follow-up tracking field |

Only collect information that is relevant to the business purpose. Missing details should remain unknown rather than being invented by the AI.

## Example enquiry

**Incoming message**

> Hi, I am looking for a 2 BHK flat in Indore. My budget is around 45 lakh. Can someone share options?

**Illustrative structured result**

| Attribute | Example |
|---|---|
| Intent | Property enquiry |
| City | Indore |
| Requirement | 2 BHK flat |
| Budget | Around ₹45 lakh |
| Needs Human | Review / sales follow-up |

This is an illustrative example, not a captured customer record or a measured result.

## Integrations

- **n8n** — workflow orchestration and webhook handling.
- **WhatsApp Cloud API** — inbound messages and outbound replies.
- **OpenAI API** — structured enquiry understanding.
- **Google Sheets API** — lead record storage.
- **Gmail** — internal team notification.

The client supplies and authorizes their own accounts and credentials. Credentials must be stored in n8n credentials or protected environment variables—not in workflow JSON, screenshots, source code, or Git commits.

## Setup requirements

Before enabling the workflow, configure:

1. An n8n instance with the workflow imported or built.
2. A Meta WhatsApp Cloud API app, registered phone number, webhook callback, and `messages` subscription.
3. An approved OpenAI API key stored securely in n8n.
4. A Google Sheet with a tab named `Leads` and the 18 column headers above in row 1.
5. Google Sheets OAuth access for the target spreadsheet.
6. Gmail access for the internal notification recipient.
7. n8n variables for the WhatsApp access token, phone number ID, verification token, and OpenAI API key.

Use placeholders for credentials in any shared configuration. Never publish real access tokens, webhook secrets, spreadsheet credentials, or private customer data.

## Validation checklist

Test with a business-owned WhatsApp number and a test contact that has explicitly opted in.

- [ ] Meta webhook verification succeeds.
- [ ] The Meta webhook is subscribed to the `messages` field.
- [ ] A text enquiry reaches the active n8n workflow.
- [ ] The AI response is valid and does not invent business facts.
- [ ] A single lead row is written to the correct Google Sheet.
- [ ] The WhatsApp reply reaches the opted-in test contact.
- [ ] The internal email notification reaches the intended team inbox.
- [ ] Missing fields and non-text message events are handled safely.
- [ ] Credentials and private customer data are absent from repository files and logs.

Do not describe the workflow as live, tested, or production-ready until these checks have actually passed in the target environment.

## Important deployment considerations

This workflow is a starting point that must be configured for each business. Before real customer use:

- **Consent:** Record and respect the customer's opt-in and communication preferences. Do not send marketing or follow-up messages without the required consent.
- **WhatsApp policy:** Outside the customer service window, use an approved message template where required. Respect opt-outs.
- **Human review:** Route sensitive, uncertain, or high-value enquiries to a person. AI output should not make binding promises or invent prices, availability, or terms.
- **Duplicate handling:** Add and test idempotency before relying on the workflow for repeated webhook deliveries. The current described flow should not be assumed to prevent duplicate lead rows.
- **Error handling:** Add monitoring and retry rules for temporary API failures, and make sure retries do not create duplicate side effects.
- **Privacy:** Define retention, access permissions, and deletion procedures for customer data in Sheets, Gmail, and n8n.
- **Business configuration:** Replace example prompts and response rules with the client's approved business information.

The separate follow-up scheduler is not part of this workflow. Do not enable automated follow-ups until consent checks, opt-out handling, duplicate protection, and sent-status tracking have been validated.

## Engagement approach

OmniEngine AI Studio can scope this workflow around your enquiry channels, lead fields, CRM or spreadsheet, response rules, and team handoff process.

1. Review the current enquiry process.
2. Agree on the required fields, response boundaries, and integrations.
3. Configure the workflow with client-owned accounts.
4. Test agreed scenarios and review the results together.
5. Document the handover and support requirements.

## Discuss this solution

**OmniEngine AI Studio**

- Website: https://www.omniengineaistudio.com/
- Email: contact@omniengineaistudio.com
- WhatsApp: +91 74156 55602

**Repository:** [AI n8n Automation](https://github.com/katreshital11-commits/ai-n8n-automation)

*AI-assisted lead handling. Clear workflows. Human control where it matters.*
