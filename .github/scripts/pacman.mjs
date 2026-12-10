// Katkı tablosundan Pac-Man animasyonunu açık ve koyu tema için üretir.
// Paketin hazır GitHub Action'ı her çalışmada kullanıcı adını ve skoru yazarın sunucusuna gönderiyor.
// Paket github platformunda yalnızca api.github.com'a bağlandığı için onu bu betikle doğrudan çalıştırıyoruz.
// gitlab platformunda ise yazarın sunucusuna bağlanıyor; platform değiştirilmemeli.
import { mkdir, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { ArcadeRenderer } from "pacman-contribution-graph";

const [username, outDir = "dist"] = process.argv.slice(2);
const accessToken = process.env.GITHUB_TOKEN;
if (!username || !accessToken) {
  console.error("Kullanım: GITHUB_TOKEN=<token> node pacman.mjs <kullanıcı-adı> [çıktı-klasörü]");
  process.exit(1);
}

// Paket oyun bitince önce svgCallback'i, ardından gameOverCallback'i çağırır
const render = (gameTheme) =>
  new Promise((resolve, reject) => {
    let svg = "";
    new ArcadeRenderer({
      game: "pacman",
      platform: "github",
      username,
      gameTheme,
      githubSettings: { accessToken },
      svgCallback: (result) => {
        svg = result;
      },
      gameOverCallback: () => resolve(svg),
    })
      .start()
      .catch(reject);
  });

await mkdir(outDir, { recursive: true });
for (const [theme, file] of [
  ["github", "pacman-contribution-graph.svg"],
  ["github-dark", "pacman-contribution-graph-dark.svg"],
]) {
  const svg = await render(theme);
  // Bozuk çıktı output dalına gitmesin: iş durur, profildeki son animasyon yerinde kalır
  if (!svg.startsWith("<svg") || !svg.trimEnd().endsWith("</svg>")) {
    throw new Error(`${file} üretilemedi`);
  }
  // Takvim boş gelirse paket oyunsuz ama geçerli bir SVG üretir, kare sayısı 0 olur
  if (svg.includes("<frames>0</frames>")) {
    throw new Error(`${file}: katkı takvimi boş geldi`);
  }
  await writeFile(join(outDir, file), svg);
  console.log(`${file}: ${Math.round(svg.length / 1024)} KB`);
}
