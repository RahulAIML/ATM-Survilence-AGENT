import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
    title: 'AwareX — Surveillance Intelligence',
    description: 'Memory-Augmented Multi-Agent Autonomous Surveillance Intelligence Platform',
}

const NAV = [
    { href: '/dashboard', label: 'DASHBOARD' },
    { href: '/cameras', label: 'CAMERAS' },
    { href: '/history', label: 'HISTORY' },
    { href: '/search', label: 'SEARCH' },
    { href: '/analytics', label: 'ANALYTICS' },
]

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="en">
            <body className={inter.className}>
                <div className="min-h-screen bg-deepDark text-white selection:bg-neonRed selection:text-white">
                    <nav className="fixed top-0 w-full z-50 glass-card px-6 py-4 flex justify-between items-center bg-black/50">
                        <a href="/" className="flex items-center gap-2">
                            <div className="w-3 h-3 rounded-full bg-neonRed animate-pulse"></div>
                            <span className="font-bold text-xl tracking-wider">
                                AWARE<span className="text-neonRed">X</span>
                            </span>
                        </a>
                        <div className="flex gap-4 md:gap-6 text-xs md:text-sm font-medium text-gray-300 overflow-x-auto">
                            {NAV.map(item => (
                                <a key={item.href} href={item.href}
                                    className="hover:text-white transition-colors whitespace-nowrap">
                                    {item.label}
                                </a>
                            ))}
                        </div>
                    </nav>
                    <main className="pt-24 px-4 md:px-6 pb-12 max-w-[1600px] mx-auto">
                        {children}
                    </main>
                </div>
            </body>
        </html>
    )
}
