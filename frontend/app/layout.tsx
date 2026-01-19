import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
    title: 'Vigilant - AI Visual Inspection',
    description: 'Real-time open-vocabulary visual inspection powered by Vision Language Models',
    keywords: ['computer vision', 'AI', 'visual inspection', 'VLM', 'deep learning'],
}

export default function RootLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <html lang="en" className="dark">
            <body className={`${inter.className} antialiased`}>
                <div className="min-h-screen">
                    {children}
                </div>
            </body>
        </html>
    )
}
