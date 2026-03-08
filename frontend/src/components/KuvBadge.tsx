import React from 'react';
import { useI18n } from '../i18n/I18nContext';

interface Props {
  kuvType: "management_substitute" | "real_owner" | "unknown";
  resolvedStatus?: "compliant" | "error" | "unclassified";
}

export const KuvBadge: React.FC<Props> = ({ kuvType, resolvedStatus }) => {
  const { t } = useI18n();
  
  let styles = "bg-brand-black-lighter text-brand-cream-dark border border-brand-black-border";
  let labelKey = "kuv.unknown";

  if (kuvType === "management_substitute") {
    styles = "bg-red-900/40 text-red-400 border border-red-800";
    labelKey = "kuv.managementSubstitute";
  } else if (kuvType === "real_owner") {
    styles = "bg-brand-teal/20 text-brand-teal border border-brand-teal/30";
    labelKey = "kuv.realOwner";
  } else if (kuvType === "unknown" && resolvedStatus) {
    if (resolvedStatus === "compliant") {
      styles = "bg-brand-teal/20 text-brand-teal border border-brand-teal/30";
      labelKey = "kuv.compliant";
    } else if (resolvedStatus === "error") {
      styles = "bg-purple-900/40 text-purple-400 border border-purple-800";
      labelKey = "kuv.error";
    } else {
      styles = "bg-amber-900/40 text-amber-400 border border-amber-800";
      labelKey = "kuv.unknown";
    }
  } else if (kuvType === "unknown") {
    styles = "bg-amber-900/40 text-amber-400 border border-amber-800";
    labelKey = "kuv.unknown";
  }

  return (
    <span className={`kuv-badge kuv-badge--${kuvType} px-2 py-1 rounded-full text-xs font-semibold ${styles}`}>
      {t(labelKey)}
    </span>
  );
};