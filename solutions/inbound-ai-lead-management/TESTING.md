# Testing and acceptance scenarios

Use test accounts and synthetic customer data. Do not message people who have not agreed to receive messages.

| Scenario | Input | Expected behavior |
|---|---|---|
| Basic enquiry | Customer asks about a service | Message is normalized; relevant fields are extracted; lead is stored; acknowledgement is prepared. |
| Missing details | Customer omits budget or city | Missing fields remain blank; AI asks one useful follow-up question. |
| Hinglish enquiry | Customer writes in Roman Hindi | Meaning is interpreted without inventing facts; response follows configured language policy. |
| Unsupported message | Image/audio/document where only text is configured | Workflow routes or acknowledges unsupported content safely. |
| Invalid AI output | AI response is malformed or missing keys | Validation catches it; unvalidated fields are not sent downstream. |
| Duplicate event | Same WhatsApp message is delivered more than once | Duplicate handling prevents unintended repeated processing, subject to the implemented idempotency design. |
| Sheets/CRM unavailable | Destination API returns an error | Failure is visible and handled under the agreed retry/recovery policy. |
| WhatsApp send failure | Messaging API rejects a response | Failure is logged for team review and manual response. |
| Human request | Customer asks to speak to a person | Workflow flags/escalates rather than pretending a human replied. |
| Opt-out | Customer asks not to receive further messages | Preference is recorded and further non-essential messaging is suppressed. |
| Outside service window | Reply is attempted outside the applicable 24-hour window | Use an approved template when required or queue for authorized action. |

## Acceptance checklist

- [ ] Each test follows the expected n8n execution path.
- [ ] No secrets or unnecessary personal data appear in logs or public artifacts.
- [ ] Lead fields are accurate and mapped correctly.
- [ ] Unknown values are not fabricated.
- [ ] Replies comply with WhatsApp rules and recorded consent.
- [ ] Duplicate and failure behavior is understood and documented.
- [ ] Human escalation reaches the named owner.
- [ ] Business owner signs off on results.

Record actual results, date, environment, and reviewer for each client deployment. Do not publish customer information or claim test success without evidence.
