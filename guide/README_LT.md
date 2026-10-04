# ZTE MF253V (Mezon) LTE dažnių juostų atrakinimas — lietuviškas vadovas

Jūsų „Mezon" ženklo **ZTE MF253V** yra **užrakintas pagal dažnių juostas** – leidžia
naudoti tik senąsias Mezon TDD juostas (**B38 + B40**) ir atsisako įprastų FDD juostų.
Tai **nėra** SIM/operatoriaus užraktas. Šis vadovas viena grįžtama AT komanda vėl
įjungia įprastas LTE juostas, kad maršrutizatorius veiktų su bet kuriuo dabartiniu
operatoriumi – **be firmware perrašymo ir be litavimo**.

> **Kam skirta:** tik **MF253V** (stalinis CPE maršrutizatorius). **MF920V** „MiFi"
> naudoja apsaugotą programinę įrangą, kuri šį metodą blokuoja, ir jam reikia kito
> (aparatinio) būdo – čia jis **neaprašomas**.

> **Atsakomybė:** tai jums priklausančios įrangos taisymas (teisė taisyti). Pakeitimas
> yra grįžtamas ir **neliečia** jūsų IMEI ar radijo kalibravimo, tačiau viską darote
> savo atsakomybe. Prieš keitimą automatiškai padaroma atsarginė kopija.

---

## Ko reikia
- ZTE MF253V, įjungtas ir prijungtas prie **Windows** kompiuterio USB laidu.
- **ZTE USB tvarkyklė** – yra `tools\drivers\Driver ZTE MF 253V.rar` (išskleiskite ir įdiekite).
- Šis aplankas (skriptai ir `tools\` turi likti kartu).

## Ar tikrai tai jūsų atvejis (nebūtina, bet rekomenduojama)
Atidarykite maršrutizatoriaus sąsają `http://192.168.0.1`. Jei įprasto operatoriaus
SIM kortelė rodo **„nėra ryšio / no service"** net esant geram signalui – tai ir yra
dažnių juostų užraktas.

---

## 1 būdas — automatinis (paprasčiausias)

1. Išskleiskite ir įdiekite ZTE tvarkyklę iš `tools\drivers\`.
2. Prijunkite MF253V USB laidu ir įjunkite. Palaukite ~30 sek.
3. **Du kartus spustelėkite `run_unlock.bat`.**
4. Skriptas:
   - automatiškai suras modemo AT prievadą,
   - parodys dabartinį juostų užraktą,
   - **padarys EFS atsarginę kopiją** (kalibravimas/NV) į `backup\`,
   - išsaugos jūsų pradinę juostų reikšmę atstatymui,
   - paprašys įrašyti **YES**,
   - įrašys naują reikšmę, perkraus modemą ir patikrins, ar pavyko.
5. Pabaigoje **įdėkite SIM kortelę** ir išjunkite/įjunkite maršrutizatorių. Dabar jis
   turėtų prisiregistruoti įprastoje FDD juostoje.

Platesniam juostų rinkiniui paleiskite iš komandinės eilutės, pvz.:
```
run_unlock.bat -Mask 1a0080800c5
```

Norėdami **viską atšaukti**:
```
run_unlock.bat -Revert
```

---

## 2 būdas — rankinis (su bet kuriuo AT terminalu)

1. Įdiekite ZTE tvarkyklę, prijunkite modemą. **Įrenginių tvarkytuvėje →
   Prievadai (COM ir LPT)** raskite **ZTE Proprietary USB Modem** COM numerį (pvz., COM4).
   Tai AT prievadas.
2. Atidarykite jį programa PuTTY / terminalu: **115200 8N1**.
3. Nuskaitykite dabartinę būseną:
   ```
   ATI
   AT+ZNLOCKBAND?
   ```
   Užrakintas Mezon įrenginys rodo: `+ZNLOCKBAND: a000000000,0` (tai tik B38+B40).
   **Užsirašykite šią reikšmę** – jos prireiks norint atstatyti.
4. (Rekomenduojama) Padarykite EFS atsarginę kopiją. Komandinėje eilutėje, šiame
   aplanke, naudodami diagnostikos COM numerį (pvz., 6), matomą kaip
   **ZTE Diagnostics Interface (COMx)**:
   ```
   cd tools\qtools
   qefs.exe -p 6 -be
   ```
   Sukuriamas `efs.mbn` – saugokite jį (jis privatus, priklauso jūsų įrenginiui).
5. Įrašykite naują juostų reikšmę (A variantas = B1+B3+B7+B8+B20 + paliekamos B38/B40):
   ```
   AT+ZNLOCKBAND=1,0,a0000800c5,0
   AT+ZNLOCKBAND?           (dabar turi rodyti a0000800c5,0)
   AT+CFUN=1,1              (perkrauti, kad įsigaliotų)
   ```
   > Dėmesio: **rašymo** formatas `AT+ZNLOCKBAND=1,0,<reikšmė>,0` skiriasi nuo
   > **skaitymo** atsakymo `+ZNLOCKBAND: <reikšmė>,0`. Rašymas su 2 argumentais grąžina ERROR.

### Juostų reikšmės (bitų kaukė)
Juosta *N* = bitas `2^(N-1)`; reikšmes sudėkite. Dažniausi variantai:

| Reikšmė | Juostos |
|---------|---------|
| `a000000000` | B38+B40 (Mezon užraktas – jūsų pradinis) |
| `a0000800c5` | **B1+B3+B7+B8+B20** + B38+B40  (rekomenduojama) |
| `1a0080800c5` | ir dar B28 + B41 |
| `1e0080800df` | viskas, ką MF253V gali palaikyti |

Įjungti juostą, kurios aparatūra nepalaiko, nepavojinga – ji tiesiog niekada nebus naudojama.

---

## Patikrinimas, ar pavyko
Įdėkite SIM (geriausiai FDD juostoje veikiantį, pvz., Tele2/BITE), išjunkite/įjunkite
ir patikrinkite `http://192.168.0.1` būseną – turi prisiregistruoti ir rodyti FDD
juostą (B1/B3/B7/B20), o ne tik B38/B40, ir internetas turi veikti.

## Atstatymas (atšaukimas)
```
AT+ZNLOCKBAND=1,0,a000000000,0     (naudokite SAVO užsirašytą pradinę reikšmę)
AT+CFUN=1,1
```
arba `run_unlock.bat -Revert`.

---

## Trikčių šalinimas
- **Skriptas rašo „No AT port found":** neįdiegta tvarkyklė, modemas neįjungtas arba
  laidas tik kroviklis. Patikrinkite Įrenginių tvarkytuvėje **ZTE Proprietary USB Modem**.
- **`AT+ZNLOCKBAND=...` grąžina ERROR:** panaudojote skaitymo (2 argumentų) formatą.
  Naudokite rašymo formatą su 4 argumentais: `AT+ZNLOCKBAND=1,0,<reikšmė>,0`.
- **Po atrakinimo vis dar „nėra ryšio":** patikrinkite, ar SIM veikia telefone, ar
  operatorius tikrai teikia aprėptį jūsų vietovėje ir ar reikšmėje yra jūsų operatoriaus juosta.
- **Windows neleidžia paleisti skripto:** naudokite `run_unlock.bat` (jis apeina
  vykdymo politiką), o ne dukart spustelėkite `.ps1`.

## Šio paketo failai
- `run_unlock.bat` / `unlock_mf253v.ps1` — automatinis įrankis.
- `TECH_SHEET.md` — tikslios reikšmės, komandų sintaksė, įrankių sąrašas.
- `README_EN.md` / `README_LT.md` — vadovas (anglų / lietuvių).
- `tools\qtools\` — qefs/qnvram ir kt. (EFS/NV atsarginė kopija) + NAND įkėlikliai.
- `tools\drivers\` — ZTE USB tvarkyklė.
- `backup\` — čia įrašoma jūsų `efs.mbn` ir pradinės reikšmės kopija (laikykite privačiai).
