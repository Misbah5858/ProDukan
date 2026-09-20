import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  Boxes,
  Globe2,
  ReceiptText,
  ShieldCheck,
  Wallet,
} from "lucide-react";

export interface LandingFeature {
  title: string;
  description: string;
  points: string[];
  icon: LucideIcon;
}

export interface LandingStep {
  title: string;
  description: string;
}

export interface LandingFaq {
  question: string;
  answer: string;
}

export const LANDING_FEATURES: LandingFeature[] = [
  {
    title: "Stock that matches the shelf",
    description:
      "Record stock in and out, watch reorder levels, and open the full movement history for any product.",
    points: ["Low-stock alerts", "SKU-level ledger", "Inventory value"],
    icon: Boxes,
  },
  {
    title: "Sales without the paper slip",
    description:
      "Create an order with line items, let the server calculate the total, and cancel cleanly when a sale is reversed.",
    points: ["Line-item orders", "Server totals", "Cancel restores stock"],
    icon: ReceiptText,
  },
  {
    title: "Payroll your team can follow",
    description:
      "Keep an employee roster, record pay periods, and see what has been paid and what is still pending.",
    points: ["Employee records", "Pay periods", "Payment history"],
    icon: Wallet,
  },
  {
    title: "Reports you can act on",
    description:
      "Open one overview for sales, stock, and payroll, then export the detail as CSV or PDF when you need it.",
    points: ["Date ranges", "Top products", "CSV and PDF export"],
    icon: BarChart3,
  },
  {
    title: "A shop page that stays in sync",
    description:
      "Publish a simple shop page on your own subdomain, with your branding and the products already in inventory.",
    points: ["Your own link", "Product catalog", "Editable content"],
    icon: Globe2,
  },
  {
    title: "Access and a record of every change",
    description:
      "Choose who can open payroll, reports, and settings. Sensitive actions are written to an append-only audit log.",
    points: [
      "Owner, manager, staff roles",
      "Owner-only audit log",
      "Notification delivery history",
      "Role-checked routes",
    ],
    icon: ShieldCheck,
  },
];

export const LANDING_STEPS: LandingStep[] = [
  {
    title: "Create your shop",
    description:
      "Sign up, name your shop, and get an owner account. No card is needed to create the workspace.",
  },
  {
    title: "Add what you sell",
    description:
      "Enter products, opening stock, and your team. Start with a handful of items and grow from there.",
  },
  {
    title: "Run the counter",
    description:
      "Record sales and stock movements as they happen, then open reports when you need to check the numbers.",
  },
];

export const LANDING_FAQ: LandingFaq[] = [
  {
    question: "Do I need a computer?",
    answer:
      "No. ProDukan runs in a browser on a phone, tablet, or computer. There is no app to install.",
  },
  {
    question: "Does it work without internet?",
    answer:
      "You need a connection to load pages and save changes. ProDukan is not an offline app.",
  },
  {
    question: "Can staff see everything?",
    answer:
      "No. The owner chooses whether a person is an owner, manager, or staff member, and sensitive actions stay with the owner.",
  },
  {
    question: "Can I export my data?",
    answer:
      "Yes. Owners and managers can export reports as CSV or PDF from the reports module.",
  },
  {
    question: "How is my shop data kept separate?",
    answer:
      "Every request is tied to your shop and checked against your role. Staff cannot open another shop's records.",
  },
  {
    question: "How much does it cost?",
    answer:
      "Pricing depends on the modules you need. Create an account or contact us and we will share the current plan for your shop.",
  },
];

export const SHOP_TYPES = [
  "Kiryana and general stores",
  "Medical stores",
  "Mobile and electronics",
  "Clothing and footwear",
  "Wholesale counters",
];
