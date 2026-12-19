// Every text the site shows. English is the source. Igbo, Hausa and Yorùbá are DRAFTS, written without a
// native-speaker review: they must be checked by a fluent speaker before families rely on them.
import type { Messages, SiteLanguage } from "./core";
import { FLOW } from "./flow";
import { CONFIRM } from "./confirm";
import { CLOCK } from "./clock";
import { LAW } from "./law";
import { ACTION } from "./action";
import { CASES } from "./cases";
import { COMPLAINT } from "./complaint";
import { COMING } from "./coming";

const en: Messages = {
  // Navigation and header
  "nav.start": "Start a case",
  "nav.clock": "Detention clock",
  "nav.cases": "My cases",
  "header.workspace": "Workspace",
  "header.demo": "Demo mode",
  "header.language": "Language",
  "brand.subtitle": "Detention clock",
  "brand.label": "CaseWatch, start a case",
  "nav.aria": "Workspace",
  "legalAid": "Get free legal aid",
  "footer.guidance": "This is guidance, not legal advice.",
  // Step bar
  "step.of": "Step {step} of 4",
  "step.1": "Tell your story",
  "step.2": "Check the details",
  "step.3": "Understand the law",
  "step.4": "Get help",
  // About panel
  "about.heading": "The detention clock",
  "about.title": "What happens next?",
  "about.s1": "Check the details from your story.",
  "about.s2": "See time in custody and dates to check.",
  "about.s3": "Find legal aid and draft a message.",
  "about.sample": "Try a sample story",
  "about.demoTitle": "About this demo",
  "about.demoText": "Use made-up details. Cases are saved on the server as samples only.",
  "app.aboutAria": "About CaseWatch",
};

const ig: Messages = {
  "nav.start": "Malite ikpe ọhụrụ",
  "nav.clock": "Oge ijide",
  "nav.cases": "Ikpe m",
  "header.workspace": "Ebe ọrụ",
  "header.demo": "Ụdị nlele",
  "header.language": "Asụsụ",
  "brand.subtitle": "Oge ijide",
  "brand.label": "CaseWatch, malite ikpe",
  "nav.aria": "Ebe ọrụ",
  "legalAid": "Nweta enyemaka iwu n'efu",
  "footer.guidance": "Ndụmọdụ ka ọ bụ, ọ bụghị ndụmọdụ iwu.",
  "step.of": "Nzọụkwụ {step} n'ime 4",
  "step.1": "Kọwaa akụkọ gị",
  "step.2": "Lelee nkọwa",
  "step.3": "Ghọta iwu",
  "step.4": "Nweta enyemaka",
  "about.heading": "Oge ijide",
  "about.title": "Kedu ihe na-esote?",
  "about.s1": "Lelee nkọwa dị n'akụkọ gị.",
  "about.s2": "Hụ oge e ji na ọgba na ụbọchị a ga-elele.",
  "about.s3": "Chọta enyemaka iwu wee dee ozi.",
  "about.sample": "Nwalee akụkọ nlele",
  "about.demoTitle": "Maka ụdị nlele a",
  "about.demoText": "Jiri nkọwa e mere n'obi. A na-echekwa ikpe dị ka ihe nlele naanị na sava.",
  "app.aboutAria": "Maka CaseWatch",
};

const ha: Messages = {
  "nav.start": "Fara sabon shari'a",
  "nav.clock": "Agogon tsarewa",
  "nav.cases": "Shari'un nawa",
  "header.workspace": "Wurin aiki",
  "header.demo": "Yanayin gwaji",
  "header.language": "Harshe",
  "brand.subtitle": "Agogon tsarewa",
  "brand.label": "CaseWatch, fara shari'a",
  "nav.aria": "Wurin aiki",
  "legalAid": "Samu taimakon shari'a kyauta",
  "footer.guidance": "Jagora ce, ba shawarar doka ba.",
  "step.of": "Mataki {step} cikin 4",
  "step.1": "Faɗa labarinka",
  "step.2": "Duba bayanai",
  "step.3": "Fahimci doka",
  "step.4": "Samu taimako",
  "about.heading": "Agogon tsarewa",
  "about.title": "Me zai biyo baya?",
  "about.s1": "Duba bayanan da ke cikin labarinka.",
  "about.s2": "Duba lokacin tsare da kwanakin da za a duba.",
  "about.s3": "Nemo taimakon shari'a kuma rubuta saƙo.",
  "about.sample": "Gwada labarin misali",
  "about.demoTitle": "Game da wannan gwaji",
  "about.demoText": "Yi amfani da bayanan da aka ƙirƙira. Ana adana shari'u a sabar a matsayin misali kawai.",
  "app.aboutAria": "Game da CaseWatch",
};

const yo: Messages = {
  "nav.start": "Bẹ̀rẹ̀ ẹjọ́ tuntun",
  "nav.clock": "Aago ìtìmọ́lé",
  "nav.cases": "Àwọn ẹjọ́ mi",
  "header.workspace": "Ibi iṣẹ́",
  "header.demo": "Ipò àdánwò",
  "header.language": "Èdè",
  "brand.subtitle": "Aago ìtìmọ́lé",
  "brand.label": "CaseWatch, bẹ̀rẹ̀ ẹjọ́",
  "nav.aria": "Ibi iṣẹ́",
  "legalAid": "Gba ìrànlọ́wọ́ òfin lọ́fẹ̀ẹ́",
  "footer.guidance": "Ìtọ́sọ́nà ni, kìí ṣe ìmọ̀ràn òfin.",
  "step.of": "Igbesẹ̀ {step} nínú 4",
  "step.1": "Sọ ìtàn rẹ",
  "step.2": "Ṣàyẹ̀wò àlàyé",
  "step.3": "Lóye òfin",
  "step.4": "Gba ìrànlọ́wọ́",
  "about.heading": "Aago ìtìmọ́lé",
  "about.title": "Kí ló máa ṣẹlẹ̀ lẹ́yìn náà?",
  "about.s1": "Ṣàyẹ̀wò àlàyé tó wà nínú ìtàn rẹ.",
  "about.s2": "Wo àkókò tí wọ́n fi wà ní àtìmọ́lé àti ọjọ́ tí o máa ṣàyẹ̀wò.",
  "about.s3": "Wá ìrànlọ́wọ́ òfin kí o sì kọ ọ̀rọ̀.",
  "about.sample": "Dán ìtàn àpẹẹrẹ wò",
  "about.demoTitle": "Nípa àdánwò yìí",
  "about.demoText": "Lo àlàyé tí a ṣe. Àwọn ẹjọ́ ni a fi pamọ́ sórí sáfà gẹ́gẹ́ bí àpẹẹrẹ nìkan.",
  "app.aboutAria": "Nípa CaseWatch",
};

const LANGS: Record<SiteLanguage, Messages> = { en, ig, ha, yo };

// Shared texts above, plus the case-flow texts from flow.ts.
export const MESSAGES: Record<SiteLanguage, Messages> = {
  en: { ...LANGS.en, ...FLOW.en, ...CONFIRM.en, ...CLOCK.en, ...LAW.en, ...ACTION.en, ...CASES.en, ...COMPLAINT.en, ...COMING.en },
  ig: { ...LANGS.ig, ...FLOW.ig, ...CONFIRM.ig, ...CLOCK.ig, ...LAW.ig, ...ACTION.ig, ...CASES.ig, ...COMPLAINT.ig, ...COMING.ig },
  ha: { ...LANGS.ha, ...FLOW.ha, ...CONFIRM.ha, ...CLOCK.ha, ...LAW.ha, ...ACTION.ha, ...CASES.ha, ...COMPLAINT.ha, ...COMING.ha },
  yo: { ...LANGS.yo, ...FLOW.yo, ...CONFIRM.yo, ...CLOCK.yo, ...LAW.yo, ...ACTION.yo, ...CASES.yo, ...COMPLAINT.yo, ...COMING.yo },
};
