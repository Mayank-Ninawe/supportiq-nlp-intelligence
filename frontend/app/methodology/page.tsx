import type { Metadata } from "next";
import WorkspaceLayout from "../../components/navigation/workspace-layout";
import { MethodologyPage } from "../../components/pages/workspace-pages";

export const metadata: Metadata = {
  title: "Methodology",
  description: "Understand SupportIQ's dataset, model, extraction and decision-policy methodology.",
};

export default function MethodologyRoute() {
  return (
    <WorkspaceLayout activePath="/methodology" section="RESOURCES" title="Methodology">
      <MethodologyPage />
    </WorkspaceLayout>
  );
}
