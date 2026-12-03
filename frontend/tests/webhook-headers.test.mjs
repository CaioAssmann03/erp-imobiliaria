import assert from "node:assert/strict";
import { test } from "node:test";

import { webhookHeaders } from "../lib/api/webhook-headers.ts";

const incoming = new Headers({
  "asaas-access-token": "asaas-secret",
  "svix-id": "msg_1",
  "svix-timestamp": "1700000000",
  "svix-signature": "v1,abc",
  cookie: "access_token=abc",
  authorization: "Bearer abc",
  "x-internal-key": "forged",
});

test("the Asaas webhook keeps its token and nothing else", () => {
  assert.deepEqual(webhookHeaders("webhooks/asaas", incoming), [["asaas-access-token", "asaas-secret"]]);
});

test("the Resend webhook keeps the three Svix signature headers", () => {
  assert.deepEqual(webhookHeaders("webhooks/resend", incoming), [
    ["svix-id", "msg_1"],
    ["svix-timestamp", "1700000000"],
    ["svix-signature", "v1,abc"],
  ]);
});

test("a header the caller did not send is not forwarded", () => {
  assert.deepEqual(webhookHeaders("webhooks/asaas", new Headers()), []);
});

test("no other route forwards a header of the caller", () => {
  for (const route of ["condominiums", "auth/login", "webhooks", "webhooks/asaas/extra", "constructor", "__proto__"]) {
    assert.deepEqual(webhookHeaders(route, incoming), [], route);
  }
});
