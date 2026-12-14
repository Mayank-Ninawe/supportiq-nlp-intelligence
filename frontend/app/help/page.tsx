import type { Metadata } from "next";
import WorkspaceLayout from "../../components/navigation/workspace-layout";
import { HelpPage } from "../../components/pages/workspace-pages";

export const metadata: Metadata = {
  title: "Help & examples",
  description: "Learn how to use SupportIQ's Ticket Workbench and interpret its results safely.",
};

export default function HelpRoute() {
  return (
    <WorkspaceLayout activePath="/help" section="RESOURCES" title="Help & examples">
      <HelpPage />
    </WorkspaceLayout>
  );
}
