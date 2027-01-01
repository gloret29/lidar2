# Montage

Pour monter le scanner pas à pas, suivre le [guide de montage](guide-montage.md).
Cette page détaille les pièces mécaniques.

![Vue éclatée](../mechanical/renders/eclate.png)

De bas en haut : boîtier et carte, tour moteur, butée, berceau, LiDAR.

## 1. Boîtier

1. Poser l'insert 1/4"-20 au fer, **par le dessous**, bien d'équerre.
2. Retirer l'ESP32 : il cache une des vis. Visser la carte sur ses quatre
   entretoises (M3 × 8), composants vers le haut, puis remettre l'ESP32.
   La prise 12 V tombe en face du trou rond, l'USB en face du rectangle.

## 2. Tour moteur

1. Glisser le moteur par le dessous, son connecteur côté canal (la face qui a la
   fenêtre du câble).
2. Visser trois coins avec des M3 × **8**, fraisées ou à tête cylindrique (des
   M3 × 10 buteraient au fond des trous du moteur, de 4 mm). Pas de rondelle :
   l'arche du volet laisse passer des têtes de 5,5 mm de large et 3 mm de haut.
3. Visser le microrupteur sur la butée, levier vers la face d'arrêt et
   **bout libre du levier vers l'extérieur**, avec deux M2 × 10. Au repos, le
   levier dépasse la face d'environ 4 mm ; on doit entendre le clic avant qu'il
   arrive au niveau de la face. Sinon, le plier très légèrement vers l'extérieur.
   Souder les fils avant la pose et les diriger vers l'extérieur, loin de l'axe.
4. Fixer la butée avec une M3 × 12 dans le quatrième coin du moteur et une
   M3 × 12 sur le côté.
5. Passer les fils du microrupteur dans une fente d'aération.

## 3. Berceau

1. Engager l'écrou M3 dans son logement, puis enfiler le berceau sur l'arbre en
   laissant **1 mm** au-dessus de la platine.
2. Le trou est en D : présenter le méplat de l'arbre face à sa partie plate, du
   côté de la tête de vis, puis serrer la vis M3 × 16. Le berceau ne doit plus tourner sur l'arbre.
3. Tourner la tête à la main : elle parcourt un demi-tour depuis la butée sans
   rien toucher, et le volet enfonce le levier juste avant de s'arrêter.

## 4. LiDAR

1. Poser le LiDAR dans son rebord, connecteur vers le bas, 3 vis M2,5.
2. Attacher le câble au berceau par un collier, le faire entrer par la fenêtre de
   la tour et l'attacher aux deux fentes à côté de la fenêtre.
3. Laisser assez de mou pour un **demi-tour complet**. Si le câble est trop
   court, le rallonger avec quatre fils.
4. Le volet passe juste au-dessus de la fenêtre : la boucle du câble doit partir
   **vers l'extérieur**. Faire un demi-tour à la main et vérifier que le volet ne
   l'accroche pas.

## 5. Fermeture

Suivre [wiring.md](wiring.md) et n'enfermer la carte qu'après la mise sous
tension. Fermer avec quatre M3 × 16 par le dessus.

Passer ensuite à la [calibration](calibration.md).
