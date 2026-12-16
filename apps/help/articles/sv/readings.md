# Avläsningar

En avläsningsomgång samlar in en avläsning per enhet, till exempel allas
vattenmätare i oktober.

## Avläsningstyper och omgångar

En administratör ställer in vad som läses av under **Inställningar >
Avläsningar > Avläsningstyper**: vilken enhetstyp det gäller, enheten (som m³), antalet
decimaler och om det är en mätare som räknar vidare. Under **Avläsningar**
öppnar du en omgång (till exempel "2026") med de datum då medlemmarna kan
rapportera.

En omgång börjar som **utkast**: kryssa i **Utkast** medan du ställer in den,
så kan ingen rapportera till den. Ta bort krysset för att publicera den. En
publicerad omgång öppnar på första datumet och stänger efter sista datumet av
sig själv, så det finns ingen status att komma ihåg att ändra. Listan och
omgångens sida visar läget: *Utkast*, *Öppnar* (ett datum), *Öppen till* (ett
datum) eller *Stängd*. Medlemmar kan rapportera, och påminnelser skickas, bara
medan en publicerad omgång är öppen.

## Att mata in avläsningar

Omgångens sida visar hur många enheter som har rapporterat och vilka som
saknas. Skriv in värden rad för rad, eller använd **Mata in** eller
**Korrigera** på en enhets sida. För en mätare är förbrukningen värdet minus
föregående avläsning. Ett värde som är lägre än förra gången, eller långt
över enhetens vanliga förbrukning, sparas men markeras **Kontrollera**.
När en omgång är stängd visar raderna värdena med **Korrigera** i stället
för inmatningsfält, och knapparna för att skicka länkar försvinner.
Har en avläsning matats in av misstag kan en administratör öppna den med
**Korrigera** och välja **Mer > Ta bort avläsning**. En sida visar först vad
som händer och riskerna, till exempel för fakturor från omgången. Enheten räknas då som att den saknar avläsning
i omgången. Det borttagna värdet syns kvar under **Historik** på samma sida.
**Exportera som CSV**, uppe på omgångens sida, laddar ner omgången.

## Startställning och mätarbyte

Gäller avläsningstyper med **Ackumulerande mätare**. Använd knappen
**Mätarbyte** under Avläsningar på enhetens sida.

- **När ni börjar använda Metra** och mätarna redan är igång: lämna
  **Gamla mätarens slutställning** tom och ange det mätaren visar i dag som
  **Nya mätarens startställning**. Den första omgången räknar då förbrukningen
  från det värdet.
- **När en mätare byts ut**: ange bytesdatum, den gamla mätarens
  slutställning och den nya mätarens startställning, oftast 0. Nästa
  förbrukning blir det som den gamla mätaren räknade sedan förra avläsningen
  plus det som den nya har räknat.

Ett byte räknas före avläsningen i den omgång som stänger samma dag eller
senare. Raden visar **Inkluderar ett mätarbyte**, och bytena listas under
**Mätarbyten** på enhetens sida. En administratör kan ta bort ett byte som
matats in av misstag.

## Medlemmarna rapporterar själva

Medlemmar får aldrig något lösenord. Varje hushålls kontakt får en personlig
länk till en sida, gjord för mobilen, där de anger avläsningen och rättar sin
egen telefon, e-post och adress. Deras ändringar visas under **Avläsningar >
Senaste ändringar via självbetjäning**.

På omgångens sida:

- **Skicka länkar till alla enheter** skickar en ny länk till varje enhets huvudkontakt via deras önskade kanal (e-post eller sms), eller via den andra om de saknar adress för den. De som saknar båda, eller vill ha post, listas för utskrivna brev.
- **Skicka påminnelse till enheter som saknar avläsning** gör detsamma för dem som inte har rapporterat.
- **Självbetjäningslänkar** skriver ut brev med en QR-kod till alla, till dem som saknar avläsning eller till dem utan telefon och e-post.

En länk för en omgång fungerar tills omgången stänger. En ny länk stoppar
personens tidigare länk, och länkar kan också stoppas för hand.

Texterna finns under **Inställningar > Meddelanden > Meddelandemallar**.

## Bild av mätaren

En admin väljer per avläsningstyp under **Bild av mätaren** om medlemmar som
rapporterar via sin länk ska bifoga en bild: **Ingen bild** (standard),
**Medlemmar kan bifoga en bild** eller **Medlemmar måste bifoga en bild**. På
mobilen kan medlemmen ta bilden direkt eller välja en bild som redan finns.
När bild krävs behövs den för en ny avläsning och varje gång medlemmen ändrar
värdet.

Personalen kan alltid bifoga, byta eller ta bort en bild när de matar in
eller rättar en avläsning. En avläsning med bild har en länk **Bild** på
omgångens sida och visar bilden på avläsningens sida. Bara inloggade som får
se avläsningar kan öppna den, och medlemmen ser sin egen bild på sin sida.

Bilderna förminskas och sparas på nytt utan plats-, kamera- och tidsuppgifter.
De sparas med övriga data och säkerhetskopior och raderas med avläsningen.
