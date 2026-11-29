# List your chat

Every listed chat gets its own page at `superbridge.chat/c/<name>/`, with a QR code and a Join button for each app it's on, and a card on the superbridge.chat home page. People can share the page, embed it, or screenshot the QR codes.

To be listed, open a pull request that adds one file to this folder.

## The rules

- **At least 2 chats**, and they must be superbridged together: a message in any one reaches all the others.
- **Public listings only.** Each chat is either open to join (`"public"`) or joined on request (`"approval"`). Private, invite-only chats can't be listed.
- **One chat per app**, each with a real invite link for that app.

A check runs on every pull request and tells you if anything is off.

## The file

Name it after the page address you want, in lowercase with dashes, e.g. `listings/local-ai.json` becomes `superbridge.chat/c/local-ai/`.

```json
{
  "name": "Your chat",
  "description": "One or two sentences about what the chat is for (20 to 400 characters).",
  "website": "https://example.org",
  "icon": "https://example.org/favicon.png",
  "provider": "Self-hosted",
  "listed": "2026-11-29",
  "chats": [
    { "platform": "telegram", "url": "https://t.me/yourgroup", "join": "public" },
    { "platform": "discord", "url": "https://discord.gg/yourinvite", "join": "public" },
    { "platform": "whatsapp", "url": "https://chat.whatsapp.com/yourinvite", "join": "approval" }
  ]
}
```

`website`, `icon` and `provider` are optional. `provider` is whoever runs your bridges (e.g. `"Electron Network"`), or `"Self-hosted"` if you run them yourself. `listed` is the day you open the pull request: chats are shown oldest first, and the home page shows the first few. `chats` needs at least two.

| `platform` | Invite link looks like |
| --- | --- |
| `matrix` | `https://matrix.to/#/#room:server` |
| `telegram` | `https://t.me/…` |
| `discord` | `https://discord.gg/…` or `https://discord.com/invite/…` |
| `signal` | `https://signal.group/#…` |
| `whatsapp` | `https://chat.whatsapp.com/…` |

To check your file before opening the pull request: `npm install` then `npm run check`.

To change a listing later (a new invite link, say), open a pull request that edits the same file.
