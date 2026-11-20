import asyncio, httpx, re
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36","Accept":"text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8","Accept-Language":"es-MX,es;q=0.9,en;q=0.8"}
async def main():
    async with httpx.AsyncClient(headers=H,follow_redirects=True) as c:
        r=await c.get("http://www.edgardos.com.mx/eAIP/",timeout=45)
        print(r.status_code,str(r.url),len(r.content))
        t=r.text
        print(t[:1500])
        for h in re.findall(r'href=["\']([^"\']+)["\']',t):
            if re.search(r'ad|enr|gen|index|menu|pdf',h,re.I): print("  ",h[:200])
asyncio.run(main())
