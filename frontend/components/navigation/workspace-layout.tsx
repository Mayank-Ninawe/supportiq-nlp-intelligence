import type { ReactNode } from "react";
import { ChevronRight } from "lucide-react";
import WorkspaceSidebar from "./workspace-sidebar";
import styles from "../workbench/workbench.module.css";

type WorkspacePath = "/" | "/model-lab" | "/evaluation" | "/methodology" | "/help";

export default function WorkspaceLayout({
  activePath,
  section,
  title,
  children,
}: {
  activePath: WorkspacePath;
  section: string;
  title: string;
  children: ReactNode;
}) {
  return (
    <div className={styles.appFrame}>
      <WorkspaceSidebar activePath={activePath} />
      <main className={styles.main} id="main-content">
        <header className={styles.topbar}>
          <div className={styles.breadcrumbs}>
            <span>{section}</span>
            <ChevronRight size={13} aria-hidden="true" />
            <strong>{title}</strong>
          </div>
          <span className={styles.topbarVersion}>SUPPORTIQ / CUSTOMER SIGNAL INTELLIGENCE</span>
        </header>
        <div className={styles.content}>{children}</div>
      </main>
    </div>
  );
}
