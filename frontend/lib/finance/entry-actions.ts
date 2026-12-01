/** O que uma linha de lançamento precisa saber para dizer o que se pode fazer com ela. */
export interface EntryActionsInput {
  origin: string;
  is_reversed: boolean;
  reversal_of: string | null;
}

/** O que a página do lote oferece para um lançamento (o servidor é quem recusa de verdade; isto só decide os botões e a frase que explica o que falta). */
export interface EntryActions {
  edit: boolean;
  remove: boolean;
  reverse: boolean;
  /** Por que falta botão (um automático, um estorno, um já estornado); `null` quando o lançamento tem todos. */
  reason: string | null;
}

/**
 * Só um lançamento **manual**, que **não foi estornado** e **não é um estorno** se edita e se apaga; os automáticos (conta paga, boleto pago) só se desfazem com o
 * estorno, e um estorno ou um lançamento já estornado não muda (o par deixaria de bater).
 */
export function entryActions(entry: EntryActionsInput): EntryActions {
  if (entry.is_reversed) return { edit: false, remove: false, reverse: false, reason: "Estornado: não se edita nem se apaga." };
  if (entry.reversal_of !== null) return { edit: false, remove: false, reverse: false, reason: "Estorno: não se edita nem se apaga." };
  if (entry.origin !== "manual") return { edit: false, remove: false, reverse: true, reason: "Automático: só se desfaz com o estorno." };
  return { edit: true, remove: true, reverse: true, reason: null };
}
