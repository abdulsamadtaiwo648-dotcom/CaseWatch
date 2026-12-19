// Translations for the 'Coming up' alarm on the clock. Drafts for native-speaker review.
import type { Messages, SiteLanguage } from "./core";

export const COMING: Record<SiteLanguage, Messages> = {
  en: {
    "coming.title": "Coming up",
    "coming.today": "ends today",
    "coming.tomorrow": "ends tomorrow",
    "coming.endsOn": "{title} ends on {date}",
    "coming.genericAction": "Ask legal aid about this date today.",
    "coming.action": "Do this now",
  },
  ig: {
    "coming.title": "Na-abịa",
    "coming.today": "na-agwụ taa",
    "coming.tomorrow": "na-agwụ echi",
    "coming.endsOn": "{title} na-agwụ na {date}",
    "coming.genericAction": "Jụọ enyemaka iwu banyere ụbọchị a taa.",
    "coming.action": "Mee nke a ugbu a",
  },
  ha: {
    "coming.title": "Yana zuwa",
    "coming.today": "ya ƙare yau",
    "coming.tomorrow": "ya ƙare gobe",
    "coming.endsOn": "{title} ya ƙare a ranar {date}",
    "coming.genericAction": "Nemi taimakon shari'a game da wannan rana yau.",
    "coming.action": "Yi wannan yanzu",
  },
  yo: {
    "coming.title": "Ó ń bọ̀",
    "coming.today": "ó parí lóní",
    "coming.tomorrow": "ó parí ọ̀la",
    "coming.endsOn": "{title} parí ní {date}",
    "coming.genericAction": "Béèrè ìrànlọ́wọ́ òfin nípa ọjọ́ yìí lónìí.",
    "coming.action": "Ṣe èyí nísinsìnyí",
  },
};
