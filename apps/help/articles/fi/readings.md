# Lukemat

Lukemakierros kerää yhden lukeman jokaiselta yksiköltä, esimerkiksi kaikkien
vesimittarit lokakuussa.

## Lukematyypit ja kierrokset

Ylläpitäjä määrittää, mitä luetaan, kohdassa **Asetukset > Lukemat > Lukematyypit**:
yksikkötyyppi, johon lukema liittyy, mittayksikkö (esimerkiksi m³),
desimaalit ja se, onko kyseessä mittari, joka jatkaa laskemista. Avaa
kohdassa **Lukemat** kierros (esimerkiksi "2026") ja aseta päivät, joina
jäsenet voivat ilmoittaa lukeman.

Kierros alkaa **luonnoksena**: ruksi **Luonnos** kierrosta valmistellessasi,
jolloin kukaan ei voi ilmoittaa siihen lukemia. Poista ruksi julkaistaksesi
kierroksen. Julkaistu kierros avautuu ensimmäisenä päivänä ja sulkeutuu
viimeisen päivän jälkeen itsestään, joten tilaa ei tarvitse muistaa vaihtaa.
Luettelo ja kierroksen sivu näyttävät tilanteen: *Luonnos*, *Avautuu* (päivä),
*Avoinna* (päivään asti) tai *Suljettu*. Jäsenet voivat ilmoittaa lukemia ja
muistutuksia lähetetään vain, kun julkaistu kierros on auki.

## Lukemien syöttäminen

Kierroksen sivu näyttää, kuinka moni yksikkö on ilmoittanut lukeman ja
keneltä se puuttuu. Kirjoita arvot rivi riviltä tai käytä yksikön sivun
toimintoa **Syötä** tai **Korjaa**. Mittarin kulutus on arvo miinus edellinen
lukema. Arvo, joka on pienempi kuin viime kerralla tai paljon yksikön
tavallista kulutusta suurempi, tallennetaan mutta merkitään **Tarkista**.
Kun kierros on suljettu, rivit näyttävät arvot ja **Korjaa**-painikkeen
syöttökenttien sijaan, eikä linkkien lähetyspainikkeita enää näytetä.
Jos lukema on syötetty vahingossa, ylläpitäjä voi avata sen toiminnolla
**Korjaa** ja valita **Lisää > Poista lukema**. Sivu näyttää ensin, mitä
tapahtuu ja mitkä riskit ovat, esimerkiksi kierroksen laskuille. Yksiköltä puuttuu silloin lukema kierroksella, ja
poistettu arvo näkyy edelleen samalla sivulla kohdassa **Historia**.
**Vie CSV-tiedostona** kierroksen sivun yläosassa lataa kierroksen tiedot.

## Alkulukema ja mittarinvaihto

Koskee lukematyyppejä, joissa on valittu **Kumulatiivinen mittari**. Käytä
yksikön sivulla Lukemat-kohdan painiketta **Mittarinvaihto**.

- **Kun otatte Metran käyttöön** ja mittarit ovat jo käytössä: jätä
  **Vanhan mittarin loppulukema** tyhjäksi ja syötä mittarin nykyinen lukema
  kohtaan **Uuden mittarin alkulukema**. Ensimmäinen kierros laskee kulutuksen
  siitä arvosta.
- **Kun mittari vaihdetaan**: syötä päivämäärä, vanhan mittarin loppulukema ja
  uuden mittarin alkulukema, yleensä 0. Seuraava kulutus on se, minkä vanha
  mittari laski edellisen lukeman jälkeen, lisättynä uuden mittarin
  laskemalla.

Vaihto lasketaan ennen sen kierroksen lukemaa, joka sulkeutuu vaihtopäivänä
tai myöhemmin. Rivillä näkyy **Sisältää mittarinvaihdon**, ja vaihdot
luetellaan yksikön sivulla kohdassa **Mittarinvaihdot**. Ylläpitäjä voi
poistaa vahingossa syötetyn vaihdon.

## Jäsenet ilmoittavat lukemansa itse

Jäsenet eivät koskaan saa salasanaa. Jokaisen talouden yhteyshenkilö saa
henkilökohtaisen linkin puhelimelle tehdylle sivulle, jossa hän syöttää
lukeman ja korjaa oman puhelinnumeronsa, sähköpostinsa ja osoitteensa.
Heidän muutoksensa näkyvät kohdassa **Lukemat > Viimeisimmät
omatoimiset muutokset**.

Kierroksen sivulla:

- **Lähetä linkit kaikille yksiköille** lähettää kunkin yksikön pääyhteyshenkilölle uuden linkin hänen ensisijaisella kanavallaan (sähköposti tai tekstiviesti) tai toisella, jos siihen ei ole osoitetta. Ne, joilla ei ole kumpaakaan tai jotka haluavat postin, listataan painettavia kirjeitä varten.
- **Lähetä muistutus yksiköille, joilta puuttuu lukema** tekee saman niille, jotka eivät ole ilmoittaneet lukemaa.
- **Itsepalvelulinkit** tulostaa kirjeet QR-koodeineen kaikille, niille joilta lukema puuttuu tai niille, joilla ei ole puhelinta eikä sähköpostia.

Kierroksen linkki toimii, kunnes kierros suljetaan. Uuden linkin
tekeminen mitätöi henkilön aiemman linkin, ja linkit voi mitätöidä myös
käsin.

Tekstit ovat kohdassa **Asetukset > Viestit > Viestipohjat**.

## Kuva mittarista

Ylläpitäjä valitsee lukematyypeittäin kohdassa **Kuva mittarista**, liittävätkö
linkin kautta ilmoittavat jäsenet kuvan: **Ei kuvaa** (oletus), **Jäsenet
voivat liittää kuvan** tai **Jäsenten on liitettävä kuva**. Puhelimella jäsen
voi ottaa kuvan heti tai valita aiemmin otetun kuvan. Kun kuva vaaditaan, se
tarvitaan uuteen lukemaan ja aina, kun jäsen muuttaa arvoa.

Henkilökunta voi aina liittää, vaihtaa tai poistaa kuvan syöttäessään tai
korjatessaan lukemaa. Lukemalla, jolla on kuva, on **Kuva**-linkki kierroksen
sivulla, ja kuva näkyy lukeman sivulla. Vain kirjautuneet käyttäjät, jotka
saavat nähdä lukemat, voivat avata sen, ja jäsen näkee oman kuvansa sivullaan.

Kuvat pienennetään ja tallennetaan uudelleen ilman sijainti-, kamera- ja
aikatietoja. Ne säilytetään muiden tietojen ja varmuuskopioiden mukana ja
poistetaan lukeman mukana.
