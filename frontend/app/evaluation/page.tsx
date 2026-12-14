import type { Metadata } from "next";
import WorkspaceLayout from "../../components/navigation/workspace-layout";
import { EvaluationPage } from "../../components/pages/workspace-pages";

export const metadata: Metadata = {
  title: "Evaluation",
  description: "Review SupportIQ's committed offline held-out evaluation evidence and limitations.",
};

export default function EvaluationRoute() {
  return (
    <WorkspaceLayout activePath="/evaluation" section="INSIGHTS" title="Evaluation">
      <EvaluationPage />
    </WorkspaceLayout>
  );
}
