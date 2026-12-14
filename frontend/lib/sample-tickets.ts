export type SampleTicket = {
  id: string;
  label: string;
  category: string;
  text: string;
};

export const sampleTickets: SampleTicket[] = [
  {
    id: "billing",
    label: "Duplicate payment",
    category: "BILLING",
    text: "I was charged twice for the same order, and one of the payments is still showing as pending.",
  },
  {
    id: "refund",
    label: "Refund delay",
    category: "REFUND",
    text: "My refund was approved last week, but I still have not received the amount in my bank account.",
  },
  {
    id: "delivery",
    label: "Missing delivery",
    category: "DELIVERY",
    text: "My order says delivered, but nothing has arrived at my address. Can you help me check it?",
  },
  {
    id: "account",
    label: "Login problem",
    category: "ACCOUNT",
    text: "I cannot sign in to my account even after resetting my password twice.",
  },
];
