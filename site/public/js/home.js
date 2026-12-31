import { initBagDrawer } from "./checkout.js";
import { fetchBootstrap, hydrateSiteChrome } from "./common.js";

async function init() {
  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site, data.lines);
    initBagDrawer(data);
  } catch {
    // Keep static HTML readable even if API fails transiently
  }
}

init();
