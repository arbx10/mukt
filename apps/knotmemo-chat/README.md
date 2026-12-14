# KnotMemo for chat

Open index.html offline. Select fictional card fields and review the vCard before downloading.
Name stays included. Corrected phone requires selection. Old number stays excluded.
No network, address book, private workspace or account required.

## Optional local chat integration

Use Erlang/OTP 27 or later with its built-in JSON module.
From this directory run the self-test, then start the local stdio adapter.

```sh
escript knotmemo.escript --test
escript knotmemo.escript
```

Use a local MCP client supporting stdio. Pass the absolute script path to escript.
Send one JSON-RPC message per line. Use only trusted local input.
The review_sample tool accepts an optional preset of work or minimal.
Clients without widget support receive a text summary. The standalone page remains available.
There is no hosted endpoint, authorization service or marketplace registration.
This sample is independent of any provider endorsement.
