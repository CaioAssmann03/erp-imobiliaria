import assert from "node:assert/strict";
import test from "node:test";

import {
  boletoState,
  canReissueDocument,
  deliveryFailureLabel,
  deliveryStatusLabel,
  payableBoletoUrl,
  pdfButton,
} from "../lib/billing/billing-documents.ts";

test("the boleto state follows the status and the registration", () => {
  assert.equal(boletoState({ status: "issued", hasRegistration: false }), "waiting");
  assert.equal(boletoState({ status: "registered", hasRegistration: true }), "active");
  assert.equal(boletoState({ status: "registered", hasRegistration: false }), "cancelled");
  assert.equal(boletoState({ status: "paid", hasRegistration: true }), "paid");
  assert.equal(boletoState({ status: "cancelled", hasRegistration: false }), "none");
});

test("only a registered document can be reissued", () => {
  assert.equal(canReissueDocument("registered"), true);
  for (const status of ["issued", "paid", "cancelled"]) assert.equal(canReissueDocument(status), false);
});

test("delivery labels are in Portuguese and unknown codes show as they are", () => {
  assert.equal(deliveryStatusLabel("delivered"), "Entregue");
  assert.equal(deliveryFailureLabel("payer_without_email"), "o pagador não tem e-mail cadastrado");
  assert.equal(deliveryFailureLabel("something_else"), "something_else");
  assert.equal(deliveryStatusLabel("weird"), "weird");
});

const BOLETO = "https://asaas.test/boleto/1";

test("the boleto link is offered while there is a boleto to open, and only over https", () => {
  assert.equal(payableBoletoUrl("registered", BOLETO), BOLETO);
  assert.equal(payableBoletoUrl("paid", BOLETO), BOLETO);
  assert.equal(payableBoletoUrl("registered", undefined), null);
  assert.equal(payableBoletoUrl("registered", "http://asaas.test/boleto/1"), null);
  assert.equal(payableBoletoUrl("issued", undefined), null);
  assert.equal(payableBoletoUrl("cancelled", BOLETO), null);
});

test("our PDF is the boleto and the main button only when there is a boleto", () => {
  const boleto = { label: "Baixar boleto", isMain: true };
  const plain = { label: "Baixar PDF", isMain: false };
  assert.deepEqual(pdfButton("registered", true), boleto);
  assert.deepEqual(pdfButton("paid", true), boleto);
  assert.deepEqual(pdfButton("issued", false), plain);
  assert.deepEqual(pdfButton("registered", false), plain);
  assert.deepEqual(pdfButton("cancelled", true), plain);
});
