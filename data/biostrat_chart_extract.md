# BOEM Biostratigraphic Chart of the Gulf of Mexico (Jurassic to Quaternary): extracted data

Source: `data/petgeo2018-008_si_003.pdf` ("Supplementary Material 3", Petroleum Geoscience 2018, doi prefix petgeo2018-008), the U.S. Dept. of the Interior / BOEM *Biostratigraphic Chart of the Gulf of Mexico Offshore Region, Jurassic to Quaternary* (Witrock et al., 2003 chart, R. B. Witrock contact on chart). One 3060 x 3960 pt page.

Extraction method: the PDF has a text layer. Text came from `pdftotext -bbox-layout`; chronozone row boundaries came from pixel-colour runs in a 72-dpi render; the bathymetric diagram was read from a 200-dpi crop and checked visually. Marker lists were assigned to chronozones by y-position, so the **row boundaries are derived, not stated in the PDF** (see Caveats).

## Contents
1. Bathymetric (paleobathymetry) zonation: the lower-right graphic (primary)
2. Legend / conventions
3. Chronostratigraphic time scale (stage boundaries, Ma)
4. BOEM chronozones and their markers (foraminifera and nannofossils)
5. Caveats / open questions

---

## 1. Bathymetric zonation (lower-right graphic)

A schematic shelf-to-abyssal profile with sea level at the top and seven depth zones, each given a numeric code. The zone boundaries are vertical lines at the points where the seafloor profile crosses each depth. The table is printed on the chart.

| Code | Zone | Depth range (m) | Depth min (m) | Depth max (m) |
|---|---|---|---|---|
| 1 | Transitional - Inner Shelf | 0 - 20 | 0 | 20 |
| 2 | Middle Shelf | 20 - 100 | 20 | 100 |
| 3 | Outer Shelf | 100 - 200 | 100 | 200 |
| 4 | Upper Slope | 200 - 500 | 200 | 500 |
| 5 | Middle Slope | 500 - 1000 | 500 | 1000 |
| 6 | Lower Slope | 1000 - 2000 | 1000 | 2000 |
| 7 | Abyssal | >2000 | 2000 | (open) |

Diagram details:
- Left-to-right order of zones along the profile is 1 to 7 (shoreward to basinward). The horizontal axis is not a scale.
- The profile is drawn on a depth axis (right edge, "Depth in meters") with ticks labelled 0, 100, 200, 500, 1000, 1500, 2000 and 2500 (non-linear spacing).
- Fill colours, shoreward to basinward: 1 olive/green wedge, 2 teal, 3 pale cyan, 4 light blue, 5 medium blue, 6 bright cyan-blue, 7 lavender.
- Zones are usable as an ordinal paleo-water-depth code (1 shallowest, 7 deepest). Zone 1 label reads "Transitional - Inner Shelf".

Machine-readable:
```csv
code,zone,depth_min_m,depth_max_m
1,Transitional - Inner Shelf,0,20
2,Middle Shelf,20,100
3,Outer Shelf,100,200
4,Upper Slope,200,500
5,Middle Slope,500,1000
6,Lower Slope,1000,2000
7,Abyssal,2000,
```

## 2. Legend / conventions (printed on chart)

- All foraminiferal markers are extinction points (LADs) unless otherwise indicated.
- (O) indicates an ostracode species.
- Calcareous nannoplanktic markers are mainly coccolith species LADs. Dinoflagellates and palynomorphs (pollen) are occasionally used.
- LAD = Last Appearance Datum; FAD = First Appearance Datum.
- Species LADs separated by a virgule "/" are either synonymous species or synchronous species.
- Species LADs separated by "=" are synchronous.
- Two or more species LADs separated by a comma are synchronous LADs (e.g. *Discoaster bollii, Catinaster calyculus*: two separate but time-equivalent coccolith extinction points).
- BOEM Chronozone: a body of rock formed during the same time span, bounded by biostratigraphic or correlative seismic markers.
- In the PDF, many foraminiferal markers are printed in blue text (and others in black). The chart does not explain the colour in its legend; it is not captured here.
- Chart columns: Time (Ma, "not to scale"), Chronostratigraphy (System / Subsystem / Series / Stage), Biostratigraphy (Foraminiferal planktic & benthic regional and local markers; Calcareous nannoplanktic regional and local markers), BOEM Chronozone code.

## 3. Time scale on the chart (Ma; the scale is "not to scale")

Printed boundary ticks. Stage assignment is by vertical position and stage order on the chart.

| Stage (top-to-base order on chart) | Base age printed at tick (Ma) |
|---|---|

| Holocene / Upper Pleistocene (top rows) | 0.20 |
| Ionian (Pleistocene) | 0.78 |
| Calabrian | 1.77 |
| Gelasian | 2.60 |
| Piacenzian | 3.58 |
| Zanclean | 5.32 |
| Messinian | 7.12 |
| Tortonian | 11.20 |
| Serravallian | 14.80 |
| Langhian | 16.40 |
| Burdigalian | 20.52 |
| Aquitanian | 23.80 |
| Chattian | 28.50 |
| Rupelian | 33.70 |
| Priabonian | 37.00 |
| Bartonian | 41.30 |
| Lutetian | 49.00 |
| Ypresian | 54.50 |
| Thanetian | 57.90 |
| Selandian | 60.90 |
| Danian | 65.00 |
| Maastrichtian | 71.30 |
| Campanian | 83.50 |
| Santonian | 85.80 |
| Coniacian | 89.00 |
| Turonian | 93.50 |
| Cenomanian | 98.90 |
| Albian | 112.20 |
| Aptian | 121.00 |
| Barremian | 127.00 |
| Hauterivian | 132.00 |
| Valanginian | 137.00 |
| Berriasian | 144.20 |
| Tithonian | 150.70 |
| Kimmeridgian | 154.10 |
| Oxfordian | 159.40 |
| Callovian | 164.40 |

Ages are exactly the numbers printed on the chart. Per project rules, they are NOT a substitute for `out/age/age_map.csv`; use this table only to cross-check or to interpret this chart.

Series / epoch labels on the chart: Pleistocene, Pliocene, Miocene (Lower, Middle, Upper), Oligocene (Lower, Upper), Eocene (Lower, Middle, Upper), Paleocene (Lower, Upper); Cretaceous: Gulfian, Comanchean (printed "Commanchean"), Coahuilan (series-column labels as printed; not mapped to Upper/Lower Cretaceous here); Jurassic: Upper, Middle.

## 4. BOEM chronozones and markers

Chronozone codes are the coloured box column on the chart. Each is listed with its row colour (RGB), the foraminiferal markers (left marker column) and the calcareous nannoplankton markers (right marker column), top to bottom (youngest to oldest). Blank lines in the PDF that separated sub-groups are not preserved.

### 4a. Recent through Oligocene (left panel)

#### PLU  (box colour RGB 255,102,0)

Foraminifera / benthic / ostracod markers:
- Globorotalia flexuosa
- Sangamon fauna

Calcareous nannoplankton markers:
- Emiliania huxleyi (base of acme)
- Pontosphaera indooceanica
- Gephyrocapsa oceanica flood
- Gephyrocapsa caribbeanica flood

#### PLM  (box colour RGB 0,255,255)

Foraminifera / benthic / ostracod markers:
- Globorotalia truncatulinoides coiling change, right-to-left Pseudoemiliania lacunosa "B"
- Trimosina "A"

Calcareous nannoplankton markers:
- Helicosphaera inversa
- Pseudoemiliania lacunosa "A"
- Gephyrocapsa caribbeanica increase
- Gephyrocapsa omega
- Gephyrocapsa parallela
- Pseudoemiliania ovata

#### PLL  (box colour RGB 153,102,0)

Foraminifera / benthic / ostracod markers:
- Stilostomella antillea
- Globorotalia incisa
- Sphaeroidinella dehiscens acme "A"
- Trimosina "A" acme
- Angulogerina magna
- Hyalinea balthica / Trimosina "B"
- Globorotalia tosaensis tosaensis
- Sphaeroidinella dehiscens acme "B"
- Angulogerina "B"
- Uvigerina hispida

Calcareous nannoplankton markers:
- Pseudoemiliania lacunosa "C" acme
- Gephyrocapsa aperta acme
- Scyphosphaera pulcherima,
- Gephyrocapsa caribbeanica (large)
- Helicosphaera sellii
- Lithostromation perdurum
- Calcidiscus macintyrei

#### PU  (box colour RGB 204,255,204)

Foraminifera / benthic / ostracod markers:
- Globorotalia crassula acme,
- Globorotalia praehirsuta
- Cristellaria "S"
- Globorotalia menardii coiling change, left-to-right
- Globorotalia exilis
- Globorotalia miocenica
- Globorotalia pertenuis
- Bolivina imporcata / "P"
- Lenticulina 1
- Textularia crassisepta / "P"
- Ceratobulimina pacifica
- Cassidulina laevigata carinata acme / "L"
- Haplophragmoides emaciatum
- Saracenaria "H"
- Globorotalia multicamerata
- Globoquadrina altispira = Valvulineria "H"
- Cyclammina sp.
- Arenaceous fauna
- Cibicides grosseperforatus
- Sphaeroidinellopsis seminulina
- Textularia 1

Calcareous nannoplankton markers:
- Discoaster brouweri,
- Calcidiscus macintyrei increase
- Discoaster brouweri "A"
- Discoaster pentaradiatus
- Discoaster surculus
- Discoaster asymmetricus
- Cycloperfolithus carlae,
- Discoaster tamalis

#### PL  (box colour RGB 128,0,0)

Foraminifera / benthic / ostracod markers:
- Buccella (Eponides) hannai acme
- Cibicides marsi
- Globorotalia margaritae
- Uvigerina rustica
- Globigerina druryi / nepenthes "B"
- Globigerina nepenthes
- Buliminella 1
- Siphotextularia jugosa / "J"
- Sigmoilina "P" / cf. schlumbergeri
- Sphaeroidinellopsis multilobata
- Globigerinoides mitra
- Globorotalia plesiotumida acme

Calcareous nannoplankton markers:
- Sphenolithus abies
- Reticulofenestra pseudoumbilica,
- Discoaster intercalcaris,
- Dictyococcites antarcticus
- Pseudosphenolithus abies "B" acme
- Sphenolithus abies "B"
- Amaurolithus tricorniculatus
- Ceratolithus acutus
- Discoaster quintatus

#### MUU  (box colour RGB 255,204,204)

Foraminifera / benthic / ostracod markers:
- Globorotalia menardii coiling change, right-to-left
- Globorotalia margaritae primitiva
- Globorotalia juanai
- Textularia "X"
- Textularia tatumi
- Bolivina denticulata
- Textularia 6
- Bigenerina irregularis / 6
- Globorotalia acostaensis coiling change, right-to-left
- Planulina renzi
- Reophax davepopei,
- Robulus "E"
- Bigenerina floridana / "A"
- Cristellaria "K"
- Melonis pompilioides increase
- Cibicides trincherasensis
- Uvigerina carapitana
- Amphistegina "E"
- Cyclammina 3
- Globorotalia lenguaensis,
- Bolivina thalmanni

Calcareous nannoplankton markers:
- Discoaster quinqueramus
- Discoaster berggrenii
- Reticulofenestra rotaria
- Discoaster berggrenii "A"
- Discoaster neohamatus
- Discoaster loeblichii
- Minylithus convallis
- Catinaster mexicanus
- Discoaster bellus,
- Discoaster calcaris
- Discoaster prepentaradiatus
- Discoaster prepentaradiatus increase

#### MLU  (box colour RGB 128,0,128)

Foraminifera / benthic / ostracod markers:
- Discorbis 12
- Bigenerina "B"
- Eponides mansfieldi
- Textularia "G"
- Globoquadrina dehiscens
- Robulus 15
- Textularia "L"
- Cibicides inflata
- Cibicides carstensi,
- Bigenerina 2
- Globorotalia mayeri
- Globorotalia siakensis
- Uvigerina 3,
- Cibicides carstensi increase

Calcareous nannoplankton markers:
- Discoaster bollii,
- Catinaster calyculus
- Discoaster hamatus
- Catinaster coalitus
- Discoaster exilis
- Helicosphaera walbersdorfensis
- Coccolithus miopelagicus

#### MUM  (box colour RGB 153,204,255)

Foraminifera / benthic / ostracod markers:
- Globorotalia fohsi robusta
- Robulus 5 / 55
- Textularia "W"
- Globorotalia fohsi lobata
- Globorotalia fohsi praefohsi
- Globorotalia fohsi fohsi
- Globorotalia peripheroacuta

Calcareous nannoplankton markers:
- Discoaster kugleri
- Discoaster kugleri acme
- Calcidiscus premacintyrei
- Cyclicargolithus floridanus
- Discoaster sanmiguelensis

#### MMM  (box colour RGB 51,153,102)

Foraminifera / benthic / ostracod markers:
- Bigenerina humblei
- Gyroidina miocenica
- Globorotalia peripheroronda
- Cristellaria "I"
- Praeorbulina glomerosa
- Cibicides opima

Calcareous nannoplankton markers:
- Sphenolithus heteromorphus
- Discoaster petaliformis
- Sphenolithus heteromorphus acme

#### MLM  (box colour RGB 255,153,0)

Foraminifera / benthic / ostracod markers:
- Robulus 53
- Amphistegina "B"
- Globorotalia siakensis coiling change, left-to-right
- Globigerinatella insueta
- Robulus "L" / 43
- Cibicides 38

Calcareous nannoplankton markers:
- Helicosphaera ampliaperta
- Discoaster deflandrei acme
- Discoaster calculosus

#### MUL  (box colour RGB 193,193,193)

Foraminifera / benthic / ostracod markers:
- Camerina 1,
- Robulus 54B = Cristellaria 54
- Saracenaria sp. / "D"
- Gyroidina "K" / 9 / 4
- Catapsydrax stainforthi

Calcareous nannoplankton markers:
- Sphenolithus belemnos
- Reticulofenestra gartneri
- Sphenolithus disbelemnos

#### MML  (box colour RGB 204,153,255)

Foraminifera / benthic / ostracod markers:
- Catapsydrax dissimilis,
- Robulus chambersi,
- Discorbis bolivarensis / "B",
- Cristellaria "A"
- Marginulina ascensionensis / "A"
- Globigerina binaensis
- Gyroidina 8
- Siphogenerina fredsmithi

Calcareous nannoplankton markers:
- Orthorhabdus serratus
- Triquetrorhabdulus carinatus,
- Triquetrorhabdulus challengeri
- Discoaster calculosus increase

#### MLL  (box colour RGB 255,0,0)

Foraminifera / benthic / ostracod markers:
- Siphonina davisi
- Planulina palmerae
- Globigerinoides primordius
- Lenticulina hanseni
- Lenticulina jeffersonensis,
- Cristellaria "R",
- Globorotalia kugleri,
- Globigerina angulisuturalis

Calcareous nannoplankton markers:
- Discoaster saundersi
- Sphenolithus dissimilis
- Cyclicargolithus abisectus
- Helicosphaera recta

#### OU  (box colour RGB 51,204,204)

Foraminifera / benthic / ostracod markers:
- Robulus "A"
- Discorbis gravelli
- Globigerina ciperoensis ciperoensis
- Heterostegina texana
- Cibicides jeffersonensis
- Bolivina perca
- Marginulina idiomorpha
- Marginulina vaginata
- Marginulina howei
- Camerina "A"
- Miogypsinoides "A"
- Cibicides hazzardi
- Globorotalia opima nana
- Globorotalia opima opima
- Cristellaria "H"
- Marginulina texana
- Bolivina mexicana

Calcareous nannoplankton markers:
- Dictyococcites bisectus
- Sphenolithus delphix,
- Ericsonia fenestrata
- Zyghrablithus bijugatus
- Sphenolithus ciperoensis
- Sphenolithus distentus

#### OL  (box colour RGB 204,204,255)

Foraminifera / benthic / ostracod markers:
- Nonion struma
- Nodosaria blanpiedi
- Discorbis "D"
- Chiloguembelina cubensis
- Textularia mississippiensis seligi
- Anomalina bilateralis
- Globigerina ampliapertura
- Spiroplectammina mississippiensis
- Globorotalia increbescens
- Textularia warreni
- Pseudohastigerina micra
- Loxostoma "B"
- Cibicides pippeni
- Cibicides mississippiensis

Calcareous nannoplankton markers:
- Sphenolithus predistentus
- Helicosphaera compacta
- Sphenolithus pseudoradians,
- Reticulofenestra hampdenensis
- Reticulofenestra umbilica
- Reticulofenestra hillae
- Ericsonia formosa
- Ericsonia subdisticha
- Discoaster nodifer
- Ismolithus recurvus

### 4b. Eocene through Jurassic (right panel)

#### EU  (box colour RGB 255,204,153)

Foraminifera / benthic / ostracod markers:
- Globorotalia cerroazulensis cocoaensis,
- Hantkenina alabamensis
- Textularia hockleyensis
- Globorotalia cerroazulensis pomeroli
- Textularia dibollensis
- Globigerinatheka tropicalis / mexicana
- Globigerinatheka semiinvoluta
- Camerina moodybranchensis,
- Camerina jacksonensis

Calcareous nannoplankton markers:
- Discoaster saipanensis,
- Micrantholithus altus
- Discoaster barbadiensis
- Chiasmolithus consuetus
- Cribrocentrum reticulatum
- Sphenolithus obtusus

#### EM  (box colour RGB 204,255,255)

Foraminifera / benthic / ostracod markers:
- Nonionella cockfieldensis
- Truncorotaloides rohri
- Discorbis yeguaensis
- Eponides yeguaensis
- Nodosaria mexicana
- Ceratobulimina eximia
- Morozovella lehneri
- Eponides guayabalensis
- Globorotalia bullbrooki
- Truncorotaloides topilensis
- Clavulinoides guayabalensis
- Operculinoides sabinensis
- Orbulinoides beckmanni
- Subbotina frontosa
- Acarinina broedermanni
- Cyclammina caneriverensis
- Discocyclina advena
- Morozovella aragonensis
- Haplocytheridea stenzeli (O)

Calcareous nannoplankton markers:
- Micrantholithus procerus,
- Chiasmolithus grandis,
- Pemma papillatum
- Pemma basquensis
- Pemma stradneri
- Pemma balium
- Sphenolithus radians
- Chiasmolithus solitus
- Chiasmolithus gigas
- Discoaster sublodoensis,
- Sphenolithus spiniger
- Rhabdosphaera inflata
- Discoaster lodoensis

#### EL  (box colour RGB 255,255,153)

Foraminifera / benthic / ostracod markers:
- Acarinina soldadoensis
- Morozovella quetra
- Acarinina angulosa
- Morozovella rex / subbotinae
- Morozovella formosa formosa
- Globorotalia wilcoxensis
- Morozovella acuta

Calcareous nannoplankton markers:
- Chiasmolithus californicus
- Tribrachiatus orthostylus
- Toweius crassus
- Tribrachiatus contortus
- Discoaster multiradiatus

#### LU  (box colour RGB 153,204,255)

Foraminifera / benthic / ostracod markers:
- Morozovella velascoensis
- Cytheridea sabinensis (O)
- Discorbis washburni
- Planulorotalites pseudomenardii
- Morozovella angulata
- Planulorotalites pusilla pusilla
- Planulorotalites compressa
- Vaginulina longiforma,
- Subbotina pseudobulloides
- Morozovella uncinata
- Vaginulina midwayana,
- Globorotalia inconstans

Calcareous nannoplankton markers:
- Fasciculithus tympaniformis
- Heliolithus kleinpellii
- Heliolithus reidelii
- Toweius eminens
- Chiasmolithus bidens
- Discoaster diastypus

#### LL  (box colour RGB 204,255,204)

Foraminifera / benthic / ostracod markers:
- Globorotalia trinidadensis
- Globoconusa daubjergensis
- Globigerina eugubina

Calcareous nannoplankton markers:
- Cruciplacolithus edwardsii
- Markalius inversus astroporus

#### KUU  (box colour RGB 0,128,0)

Foraminifera / benthic / ostracod markers:
- Abathomphalus mayaroensis
- Globotruncana contusa
- Gansserina gansseri
- Rosita fornicata
- Globotruncana ventricosa
- Globotruncana lapparenti
- Globotruncana calcarata
- Globorotalites micheliniana
- Globotruncana elevata
- Archaeoglobigerina bosquensis
- Stensioina exsculpta exsculpta
- Marginotruncana marginata
- Marginotruncana coronata
- Whiteinella baltica
- Planoglobulina taylorana
- Dicarinella asymetrica
- Whiteinella inornata
- Marginotruncana sinuosa
- Hedbergella delrioensis
- Stensioina granulata granulata
- Dicarinella concavata,
- Marginotruncana renzi
- Dicarinella imbricata
- Hedbergella amabilis

Calcareous nannoplankton markers:
- Micula decussata
- Micula prinsii FAD
- Micula murus FAD
- Watznaueria barnesae FAD
- Nephrolithus frequens FAD
- Reinhardites levis
- Tetralithus trifidus
- Tranolithus phacelosus
- Aspidolithus parcus constrictus
- Reinhardites anthophorus "A"
- Eiffellithus eximius
- Aspidolithus parcus parcus
- Reinhardites anthophorus "B"
- Lithastrinus grillii
- Bukryaster hayi
- Broinsonia enormis
- Marthasterites furcatus
- Eprolithus floralis
- Zeugrhabdotus noeliae
- Lithastrinus moratus
- Quadrum gartneri
- Stoverius achylosus

#### KLU  (box colour RGB 51,51,153)

Foraminifera / benthic / ostracod markers:
- Dicarinella hagni
- Planulina eaglefordensis
- Helvetoglobotruncana helvetica
- Praeglobotruncana stephani,
- Helvetoglobotruncana praehelvetica
- Globigerinelloides bentonensis
- Rotalipora cushmani
- Rotalipora greenhornensis
- Rotalipora appenninica
- Rotalipora reicheli
- Lenticulina gaultina,
- Fossocytheridea lenoirensis (O),
- Favusella washitensis
- Textularia rioensis
- Rotalipora gandolfii

Calcareous nannoplankton markers:
- Chiastozygus platyrhethum
- Parhabdolithus achlyostaurion
- Calculites axosuturalis
- Parhabdolithus asper
- Microstaurus chiastius
- Axopodorhabdus albianus
- Lithraphidites acutus
- Lithraphidites pseudoquatratus
- Coriollithon kennedyi

#### KUL  (box colour RGB 255,204,153)

Foraminifera / benthic / ostracod markers:
- Planomalina buxtorfi
- Rotalipora ticinensis
- Ticinella roberti
- Cythereis fredericksburgensis (O), Cyth. brevis (O)
- Cytheridea goodlandensis (O), C. oliverensis (O)
- Biticinella breggiensis
- Ammobaculites goodlandensis

Calcareous nannoplankton markers:
- Hayesites albiensis
- Braarudosphaera africana
- Braarudosphaera hockwoldensis
- Prediscosphaera columnata
- Crucicribrum anglicum

#### KML  (box colour RGB 51,204,204)

Foraminifera / benthic / ostracod markers:
- Dictyoconus walnutensis
- Eocytheropteron trinitiensis (O)
- Orbitolina texana
- Rehacythereis ? aff. R. glabrella (O)

Calcareous nannoplankton markers:
- Rucinolithus irregularis

#### KLL  (box colour RGB 128,0,128)

Foraminifera / benthic / ostracod markers:
- Ticinella bejaouaensis
- Planomalina cheniourensis
- Epistomina sp.
- Globigerinelloides algerianus
- Globigerinelloides blowi
- Schackoina cabri
- Globuligerina hoteriva
- Hedbergella sigali
- Choffatella decipiens
- Schuleridea lacustris (O)
- Clavihedbergella eocretacea
- Everticyclammina virginulina
- Schuleridea acuminata (O)
- Hutsonia vulgaris / callahani (O)
- Pentaschuleridea pentagonalis (O)

Calcareous nannoplankton markers:
- Eprolithus antiquus
- Conusphaera mexicana,
- Micrantholithus obtusus
- Nannoconus kamptneri
- Micrantholithus hoschulzii
- Nannoconus steinmanni
- Conusphaera rothii
- Nannoconus colomii
- Nannoconus abundans
- Calcicalathina oblongata
- Lithraphidites bollii
- Speetonia colligata
- Cruciellipsis cuvillieri
- Tubodiscus verenae
- Rucinolithus wisei
- Diadorhombus rectus
- Micrantholithus speetonensis
- Polycostella senaria
- Polycostella beckmanni

#### JU  (box colour RGB 129,129,129)

Foraminifera / benthic / ostracod markers:
- Gallaecytheridea postrotunda (O)
- Buccicrenata italica increase
- Epistomina uhligi
- Epistomina stellacostata
- Epistomina mosquensis
- Alveosepta jaccardi
- Globuligerina oxfordiana
- Paalzowella feifeli

Calcareous nannoplankton markers:
- Hexalithus noelae
- Stephanolithion bigotii bigotii
- Stephanolithion bigotii maximum
- Discorhabdus jungii
- Stephanolithion speciosum

#### JM  (box colour RGB 51,153,102)

Foraminifera / benthic / ostracod markers:
- Reinholdella crebra
- Epistomina regularis
- Epistomina coronata

Calcareous nannoplankton markers:
- Stephanolithion hexum
- Watznaueria crucicentralis

## 5. Caveats / open questions

- **Which graphic is "the biozone graphic"?** I took it to be the Bathymetric Zonation diagram (lower right of the page). If you meant the BOEM Chronozone column or something else, section 4 covers the chronozones but only at row level.
- Chronozone row boundaries were derived from colour edges in a render, and markers were assigned by their vertical position. A marker printed exactly on a boundary could belong to the neighbouring row; check against the PDF for anything critical.
- Line wraps: where a species name wrapped over two printed lines, it may appear as two list items. Marker group spacing and blue/black text colour are lost.
- Stage names are printed vertically in the PDF; the stage-to-chronozone mapping is not stored here, only the printed boundary ages. The chart does not label a chronozone-to-stage table, so none is invented.
- The top of the Quaternary section (Holocene, "Upper", "Ionian", Calabrian) uses older Pleistocene/Pliocene conventions (Gelasian placed in the Pliocene). The chart's labels are kept as printed.
- Chronozone names in section 4 are labelled by the printed code only. Epoch/series per code is not stated on the chart beyond row position.
