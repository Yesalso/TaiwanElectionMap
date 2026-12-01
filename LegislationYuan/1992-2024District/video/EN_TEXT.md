# English Copy Sheet — Legislative Yuan Election Board

This file is the **single source of truth** for every English string used by
`render_board_en.py`. Each row maps the original Chinese text shown on the
Chinese board to the English text shown on the English board.

The renderer reads all `| Chinese | English |` rows below at runtime.

Design rules:
- **Fonts are unchanged.** The English board uses the exact same font files
  (`gensekigothic-h.ttc` for text, `Noto Sans` for digits) as the Chinese board.
- **Vote counts are the only exception to "use English":** `603萬5971票` becomes
  the Western thousands-separated numeral `6,035,971` (no unit word).
- Major parties keep short English names / abbreviations so they fit the same
  card geometry. Small parties use the official English party names listed in
  Wikipedia's election-result tables (En_wiki.txt). Party leaders use their
  standard English spellings.

---

## Titles (one per election)

| Chinese | English |
|---|---|
| 第七屆立法院立法委員選舉 | 7th Legislative Yuan Election |
| 第八屆立法院立法委員選舉 | 8th Legislative Yuan Election |
| 第九屆立法院立法委員選舉 | 9th Legislative Yuan Election |
| 第十屆立法院立法委員選舉 | 10th Legislative Yuan Election |
| 第十一屆立法院立法委員選舉 | 11th Legislative Yuan Election |

## Group / panel labels

| Chinese | English |
|---|---|
| 區域立法委員 | District |
| 不分區立法委員 | Party List |
| 原住民 | Indigenous |
| 主席 | Chair |
| 年 |  |
| 月 | / |
| 日 |  |
| 萬 |  |
| 票 |  |

## Major parties (cards)

| Chinese | English |
|---|---|
| 中國國民黨 | KMT |
| 民主進步黨 | DPP |
| 台灣民眾黨 | TPP |
| 時代力量 | NPP |
| 無黨籍 | Independent |
| 親民黨 | PFP |
| 新黨 | New Party |
| 無黨團結聯盟 | NSU |
| 無黨團 結聯盟 | NSU |
| 台灣團結聯盟 | TSU |
| 台灣基進 | TSP |

## All other parties (small-party lists)

| Chinese | English |
|---|---|
| 一邊一國行動黨 | Taiwan Action Party Alliance |
| 世界和平黨 | World Peace Party |
| 中國和平統一黨 | Chinese Peace Unification Party |
| 中國生產黨 | Chinese Production Party |
| 中華台商愛國黨 | Taiwan Businessmen Party |
| 中華婦女黨 | Chinese Women's Party |
| 中華愛國同心黨 | Chung Hua Ai Kuo Tung Hsin Dang |
| 中華文化共和黨 | Chinese Culture Republican Party |
| 中華文化復興在理黨 | Chinese Culture Revival Party |
| 中華新住民黨 | Chinese New Inhabitant Party |
| 中華民國機車黨 | The Motorists' Party of ROC |
| 中華民國臺灣基本法連 | Taiwan Basic Laws Party |
| 中華民國臺灣基本法連線 | Taiwan Basic Laws Party |
| 中華照生黨 | Cheng Hua Chao Sheng Dang |
| 中華統一促進黨 | Chinese Unification Promotion Party |
| 中華聯合黨 | Cheng Hua United Party |
| 人民最大黨 | The People Union Party |
| 人民民主陣線 | People's Democratic Front |
| 人民民主黨 | People's Democratic Party |
| 信心希望聯盟 | Faith And Hope League |
| 健保免費連線 | National Health Service Alliance |
| 公民黨 | Civil Party |
| 制度救世島 | Institutional Island of Saving the World |
| 制憲聯盟 | Constitutional Conventions of Taiwan |
| 勞動黨 | Labor Party |
| 勞工黨 | Labour Party |
| 台澎黨 | Sovereign State for Formosa & Pescadores Party |
| 台灣主義黨 | Taiwanism Party |
| 台灣動物保護黨 | Taiwan Animal Protection Party |
| 台灣國民會議 | Taiwan National Congress |
| 台灣國民黨 | Taiwan Nationalist Party |
| 台灣工黨 | Taiwan Labor Party |
| 台灣整復師聯盟工黨 | Taiwan Manipulative Therapist Union Labor Party |
| 台灣未來黨 | Taiwan Future Party |
| 台灣民意黨 | Public Opinion Party |
| 台灣獨立黨 | Taiwan Independence Party |
| 台灣綠黨 | Green Party Taiwan |
| 台灣維新 | Taiwan Renewal Party |
| 台灣農民黨 | Taiwan Farmers' Party |
| 台灣雙語無法黨 | MiLinguall Party |
| 台灣革命黨 | Taiwan Revolutionary Party |
| 台灣麻將最大黨 | Taiwan Mahjong Greatest Party |
| 司法改革黨 | Judicial Revolution Party |
| 司法正義黨 | Law Justice Party |
| 合一行動聯盟 | United Action Alliance |
| 和平鴿聯盟黨 | Peace Dove Alliance Party |
| 喜樂島聯盟 | Formosa Alliance |
| 國會政黨聯盟 | Congress Party Alliance |
| 圓黨 | Round Party |
| 大愛憲改聯盟 | Constitutional Reform Alliance |
| 大道慈悲濟世黨 | Great Mercy and Charity Party |
| 天宙和平統一家庭黨 | Tianzhou Peaceful Unity Family Party |
| 安定力量 | Stabilizing Force Party |
| 宗教聯盟 | Interfaith Union |
| 客家黨 | Hakka Party |
| 家庭基本收入 | Family Basic Income |
| 小民參政歐巴桑聯盟 | Taiwan Obasang Political Equality Party |
| 復康聯盟黨 | Rehabilitation Alliance Party |
| 樹黨 | Trees Party |
| 正黨 | Righteous Party |
| 民主自由黨 | Democratic Liberal Party |
| 民國黨 | Minkuotang |
| 民生公益 | Min Sheng Gong Yi |
| 泛盟黨 | Pan-Pacific E.P. Union Party |
| 洪運忠義黨 | Hongyun Loyalty Party |
| 社會民主黨 | Social Democratic Party |
| 社會福利黨 | Social Welfare Party |
| 第三社會黨 | Third Society Party |
| 紅黨 | Home Party |
| 經濟黨 | Economic Party |
| 綠黨 | Green Party Taiwan |
| 綠黨社會民主黨聯盟 | Green–Social Democratic Coalition |
| 聾國黨 | Deaf Nation Party |
| 自由台灣黨 | Free Taiwan Party |
| 臺灣前進黨 | Taiwan Forward Party |
| 興中同盟會 | Hsing Chung Ting Meng Hui |
| 言論自由聯盟 | Free Speech Coalition |
| 軍公教聯盟黨 | Military, Civil and Faculty Alliance Party |
| 金門高粱黨 | Kinmen Kao-Liang Party |

## Party leaders (shown as "Chair: <name>" on the district cards)

| Chinese | English |
|---|---|
| 朱立倫 | Eric Chu |
| 賴清德 | William Lai |
| 柯文哲 | Ko Wen-je |
| 王婉諭 | Wang Wan-yu |
| 蔡英文 | Tsai Ing-wen |
| 馬英九 | Ma Ying-jeou |
| 吳伯雄 | Wu Po-hsiung |
| 陳水扁 | Chen Shui-bian |
| 林炳坤 | Lin Pin-kuan |
| 郁慕明 | Yu Mu-ming |
| 黃昆輝 | Huang Kun-huei |
| 宋楚瑜 | James Soong |
| 黃國昌 | Huang Kuo-chang |
| 卓榮泰 | Cho Jung-tai |
| 吳敦義 | Wu Den-yih |
| 徐永明 | Hsu Yung-ming |
| 陳奕齊 | Chen Yi-chi |
