import "./globals.css";import "maplibre-gl/dist/maplibre-gl.css";import type {Metadata} from "next";import {Providers} from "../components/providers";
export const metadata:Metadata={title:"Jihesabu Census Operations Dashboard",description:"Census monitoring command centre"};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body><Providers>{children}</Providers></body></html>}
