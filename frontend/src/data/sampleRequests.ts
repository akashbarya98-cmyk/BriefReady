export interface SampleRequestPreset {
  id: string;
  label: string;
  text: string;
}

export const SAMPLE_REQUESTS: SampleRequestPreset[] = [
  {
    id: "business-classic",
    label: "Business Website",
    text: "Build a modern business website with a contact form as soon as possible.",
  },
  {
    id: "ecommerce-redesign",
    label: "E-commerce Website",
    text: "Hey, our current online store looks outdated and slow. We need a fresh redesign with better mobile checkout and maybe a blog. Hoping to launch next month if we can keep costs reasonable.",
  },
  {
    id: "saas-booking",
    label: "SaaS Booking Platform",
    text: "Looking for a web app where our coaching clients can book sessions, pay online, and get reminders. Keep it super simple and clean like Calendly but with our branding.",
  },
];
