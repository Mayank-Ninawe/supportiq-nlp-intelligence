"use client";

import Link from "next/link";
import { Fragment } from "react";
import {
  ArrowUpRight,
  BookOpen,
  CircleHelp,
  Gauge,
  Inbox,
  Layers3,
  LockKeyhole,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import styles from "../workbench/workbench.module.css";

type WorkspacePath = "/" | "/model-lab" | "/evaluation" | "/methodology" | "/help";

const navigationGroups: {
  label: string;
  items: { href: WorkspacePath; label: string; icon: LucideIcon }[];
}[] = [
  {
    label: "WORKSPACE",
    items: [{ href: "/", label: "Ticket workbench", icon: Inbox }],
  },
  {
    label: "INSIGHTS",
    items: [
      { href: "/model-lab", label: "Model laboratory", icon: Layers3 },
      { href: "/evaluation", label: "Evaluation", icon: Gauge },
    ],
  },
  {
    label: "RESOURCES",
    items: [
      { href: "/methodology", label: "Methodology", icon: BookOpen },
      { href: "/help", label: "Help & examples", icon: CircleHelp },
    ],
  },
];

function BrandMark() {
  return (
    <svg
      className={styles.brandMark}
      viewBox="0 0 40 40"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M20 3.5 35 12v16L20 36.5 5 28V12L20 3.5Z"
        stroke="currentColor"
        strokeWidth="1.25"
      />
      <path
        d="m20 9 9.5 5.5v11L20 31l-9.5-5.5v-11L20 9Z"
        fill="#C9F36B"
        stroke="currentColor"
        strokeWidth="1.1"
      />
      <path
        d="M20 9v22m9.5-16.5L20 20l-9.5-5.5"
        stroke="#526B35"
        strokeWidth="1.1"
      />
    </svg>
  );
}

export default function WorkspaceSidebar({
  activePath,
}: {
  activePath: WorkspacePath;
}) {
  return (
    <aside className={styles.sidebar} aria-label="SupportIQ workspace navigation">
      <Link href="/" className={styles.brand} aria-label="SupportIQ home">
        <BrandMark />
        <span className={styles.brandCopy}>
          <span className={styles.brandName}>SupportIQ</span>
          <span className={styles.brandSubtitle}>CUSTOMER SIGNAL INTELLIGENCE</span>
        </span>
      </Link>

      <div className={styles.workspaceSwitcher}>
        <span className={styles.workspaceGlyph}>S</span>
        <span className={styles.workspaceCopy}>
          <span className={styles.workspaceLabel}>WORKSPACE</span>
          <span className={styles.workspaceName}>Support operations</span>
        </span>
        <span className={styles.workspaceChevron} aria-hidden="true">⌄</span>
      </div>

      <nav className={styles.sidebarNav} aria-label="Primary navigation">
        {navigationGroups.map((group, groupIndex) => (
          <Fragment key={group.label}>
            {groupIndex > 0 ? (
              <span className={`${styles.navSectionLabel} ${styles.navSectionSpaced}`}>
                {group.label}
              </span>
            ) : (
              <span className={styles.navSectionLabel}>{group.label}</span>
            )}
            {group.items.map(({ href, label, icon: Icon }) => {
              const isActive = href === activePath;
              return (
                <Link
                  href={href}
                  key={href}
                  className={`${styles.navItem} ${isActive ? styles.navItemActive : ""}`}
                  aria-current={isActive ? "page" : undefined}
                >
                  <Icon size={17} strokeWidth={1.8} aria-hidden="true" />
                  <span>{label}</span>
                  {isActive ? (
                    <span className={styles.navActiveMark} aria-hidden="true" />
                  ) : null}
                </Link>
              );
            })}
          </Fragment>
        ))}
      </nav>

      <div className={styles.sidebarBottom}>
        <div className={styles.sidebarPrivacy}>
          <span className={styles.privacyIcon}><LockKeyhole size={14} /></span>
          <span>
            <strong>API submission</strong>
            <small>Your message is sent only when you request analysis.</small>
          </span>
        </div>
        <Link href="/design-system" className={styles.foundationLink}>
          <span>Design foundation</span>
          <ArrowUpRight size={14} aria-hidden="true" />
        </Link>
        <div className={styles.sidebarVersion}>
          <span>SUPPORTIQ</span>
          <span>WORKSPACE PREVIEW / 0.1</span>
        </div>
      </div>
    </aside>
  );
}
