import type { Metadata } from 'next';
import './globals.css';
import Navbar from '@/components/Navbar';

export const metadata: Metadata = {
  title: 'VirtualPharma India — India-Specific Drug Testing Platform',
  description:
    'India-calibrated virtual drug testing platform with population-specific PBPK parameters from IndiGen, NFHS-5, and peer-reviewed pharmacogenomics data.',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0a0e1a]">
        <Navbar />
        <main className="pt-16">{children}</main>
      </body>
    </html>
  );
}
