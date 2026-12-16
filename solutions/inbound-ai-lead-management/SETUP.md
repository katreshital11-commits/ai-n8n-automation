# Setup and deployment checklist

Use this checklist to configure the solution in a client's own n8n environment. It is not a one-click deployment. Work with the business owner or an authorized administrator.

## 1. Confirm scope

- [ ] Confirm business type, enquiry channels, service area, and operating hours.
- [ ] Agree the fields to collect (for example: name, city, requirement, budget, timeline).
- [ ] Define what AI may answer and what must go to a human.
- [ ] Approve customer-facing response wording and internal recipients.
- [ ] Define consent, privacy, retention, and access requirements.

## 2. Prepare services

- [ ] Create or confirm an n8n workspace.
- [ ] Configure Meta WhatsApp Business Account and Cloud API phone number.
- [ ] Configure inbound webhook callback and subscribe to the `messages` field.
- [ ] Create AI provider credentials in n8n.
- [ ] Create a Google Sheet with agreed headers, or configure the CRM.
- [ ] Configure Gmail or another internal notification service.

Store secrets in n8n Credentials or secure environment variables. Never hardcode API keys, access tokens, or passwords in workflow nodes or GitHub files.

## 3. Configure the workflow

- [ ] Receive inbound webhook events.
- [ ] Handle text messages and safely route unsupported message types.
- [ ] Normalize sender ID, message ID, timestamp, and message text.
- [ ] Prepare a constrained AI request with business-approved context.
- [ ] Require structured output and validate it before use.
- [ ] Keep unknown fields blank; never invent facts such as prices or availability.
- [ ] Map validated fields to sheet/CRM columns.
- [ ] Prepare a concise acknowledgement or one relevant question.
- [ ] Notify the correct internal team.
- [ ] Add a human handoff path for uncertain or sensitive requests.

## 4. Messaging compliance

- [ ] Record opt-in where required and respect opt-out requests.
- [ ] Use free-form replies only within the applicable 24-hour customer service window.
- [ ] Use an approved WhatsApp template when required.
- [ ] Do not initiate unsolicited promotional messaging.
- [ ] Confirm authority to process and retain submitted customer data.

## 5. Test before activation

- [ ] Test a normal text enquiry using an authorized test number.
- [ ] Test missing name, city, budget, and timeline.
- [ ] Test Hindi, English, and Hinglish if in scope.
- [ ] Test unsupported media and empty payloads.
- [ ] Confirm AI does not invent inventory, prices, or appointment confirmations.
- [ ] Confirm sheet/CRM field mapping.
- [ ] Confirm WhatsApp reply reaches only the intended test recipient.
- [ ] Confirm internal notification recipient and content.
- [ ] Test duplicate webhook delivery and downstream service failures.
- [ ] Review n8n execution logs and resolve errors.

## 6. Go-live approval

- [ ] Business owner approves sample conversations and data fields.
- [ ] Authorized administrator confirms Meta, AI, Sheets/CRM, and email access.
- [ ] Human owner and escalation route are documented.
- [ ] Monitoring and incident contact are agreed.
- [ ] Production activation is explicitly approved.

A successful manual node execution is not the same as a complete end-to-end test. Do not describe the workflow as production-ready until the full path has been validated in the target environment.
