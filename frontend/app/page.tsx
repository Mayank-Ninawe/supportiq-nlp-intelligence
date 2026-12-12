import type { Metadata } from "next";
import Workbench from "../components/workbench/workbench";

export const metadata: Metadata = {
  title: "Ticket Workbench",
  description:
    "Prepare a customer-support message for clear, evidence-led analysis with SupportIQ.",
};

export default function HomePage() {
  return <Workbench />;
}
