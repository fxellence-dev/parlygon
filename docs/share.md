[← Parlygon](../README.md)

# Share your models

These steps were tested on a Mac. Let a few people use the models on it. Their runs, code and web searches stay on their own computers. Your own runs go first,
then one person at a time.

**People reach your Mac through [Tailscale](https://tailscale.com/), a private network.** ⚠️ Never put Ollama itself on a network, because it
does not check who is asking, and never use Tailscale *Funnel*, which opens the service to the whole internet.

**Once, to set it up:**

1. 👤 Install Tailscale on your Mac and sign in.
2. 👤 On the [DNS page](https://login.tailscale.com/admin/dns), switch on **MagicDNS** and **HTTPS Certificates**. Your Mac's name then appears in a
   public list of certificates, so rename the Mac first on the [Machines page](https://login.tailscale.com/admin/machines) if you don't want that.
3. 👤 On the [access page](https://login.tailscale.com/admin/acls/file), let guests reach only this service. Save a copy of the old text, then replace
   the `grants` part, with your Mac's own Tailscale address in place of `100.x.y.z`:

   ```json
   "grants": [
     {"src": ["autogroup:member"], "dst": ["*"], "ip": ["*"]},
     {"src": ["autogroup:shared"], "dst": ["100.x.y.z"], "ip": ["tcp:443"]},
   ],
   ```

4. Connect the service to your private network:

   ```sh
   tailscale serve --bg 8770
   ```

   It prints your address, such as `https://my-mac.example.ts.net`. If the command is not found, use
   `/Applications/Tailscale.app/Contents/MacOS/Tailscale` in place of `tailscale`.

**Each time you want to share**, run this and leave the window open:

```sh
agentteam share
```

**For each person:**

1. 👤 On the Machines page, open **⋯ → Share** next to your Mac and send them the invitation.
2. 👤 Make a code. It is shown once and works like a password, so send it privately:

   ```sh
   agentteam keys add Sam --address https://my-mac.example.ts.net
   ```

3. They install Parlygon with choice B ([step 2B](install.md#step-2b-shared-models-through-tailscale) is their Tailscale part), and paste the whole code in **Settings → Connections → Shared models**.

**Check:** `https://my-mac.example.ts.net/models` in a browser says `This key is not accepted`. That is right: it answers, and it refuses people
without a key.

**Keep it off the internet:**

- **Check that it is private:** `tailscale serve status` must say `(tailnet only)` next to your address. If it says `Funnel on`, it is public: run
  `tailscale funnel reset`, then `tailscale serve --bg 8770` again.
- **Don't open a port** for Parlygon or Ollama in your router. Tailscale doesn't need it.
- **Protect your Tailscale account** with two-step sign-in at Google, Microsoft, Apple or GitHub. Whoever gets into it gets into your network.
- **Keep the access rule** from step 3 of the setup. Without it, guests can try every service on your Mac, not only this one.
- **Look at the [Machines page](https://login.tailscale.com/admin/machines) now and then.** Remove devices you don't know or no longer use.
- **When someone leaves**, remove their key *and* stop sharing the Mac with them on the Machines page. If a laptop is lost, remove its key at once.
- **To stop sharing completely:** close `agentteam share`, and run `tailscale serve reset`. This also removes anything else you publish with Tailscale Serve.

`agentteam keys list` shows who has a key. `agentteam keys remove Sam` ends Sam's access from the next question.
`~/.config/agentteam/shared.log` shows who used which model and how much, but never what they asked. Someone with a key can ask the models
anything, also without this app.
