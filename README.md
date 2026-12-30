# Mergentheim 1513: скиллы строительства

**In short:** agent skills for building a late medieval town in Blender and Godot: timber-framed houses, gates, bridges, a water castle, a church, a watermill, streets and gardens. They come from a one-developer project that rebuilds Mergentheim (Germany) as it may have looked in July 1513. The texts are in Russian.

![Город из прогулки в Godot](bilder/stadt.jpg)

Скиллы учат ИИ-агента строить так, как строил плотник или каменщик: сначала остов и опоры, потом заполнение, потом износ. В каждом есть порядок работы, размеры, частые ошибки и способ проверить результат в движке.

| Дом 13 на Ochsengasse, рендер Blender | Он же по частям |
|---|---|
| ![Дом 13](bilder/ochsengasse-13.jpg) | ![Разборка дома 13](bilder/zerlegt.jpg) |

## Скиллы

| Скилл | Чему учит |
|---|---|
| [fachwerk-construction](.agents/skills/fachwerk-construction/SKILL.md) | Фахверк с нуля: план, узлы, стены, проёмы, крыша, отделка, приёмка. С чертежами и учебными скриптами. **Начни с него** |
| [build-townhouse](.agents/skills/build-townhouse/SKILL.md) | Дом на каменном низе, торговая галерея, ратуша |
| [build-gate](.agents/skills/build-gate/SKILL.md) | Городские ворота, башни, стена и боевой ход |
| [build-castle](.agents/skills/build-castle/SKILL.md) | Водный замок, ров и мост |
| [build-church](.agents/skills/build-church/SKILL.md) | Каменная церковь: неф, хор, своды, стропила |
| [build-bridge](.agents/skills/build-bridge/SKILL.md) | Каменный мост на сводах и дубовый настил |
| [build-watermill](.agents/skills/build-watermill/SKILL.md) | Водяная мельница с колесом и передачей |
| [build-road](.agents/skills/build-road/SKILL.md) | Улица, двор, мощение, сток, проезд воза |
| [build-green](.agents/skills/build-green/SKILL.md) | Огород, плодовый сад, виноградник, плетень |
| [build-props](.agents/skills/build-props/SKILL.md) | Воз, утварь, приметы ремёсел |
| [age-surfaces](.agents/skills/age-surfaces/SKILL.md) | Износ камня, дерева и вещей |
| [use-materials](.agents/skills/use-materials/SKILL.md) | Общие материалы и их перенос из Blender в Godot |
| [generate-images](.agents/skills/generate-images/SKILL.md) | Генератор изображений как эскиз, источник текстур и мерка качества |
| [export-to-game](.agents/skills/export-to-game/SKILL.md) | Уровни детализации, коллизии, сборка города, замеры |

## Как взять себе

Скопируй папку скилла в каталог своего агента. Для Claude Code это `.claude/skills/`, для Codex `.agents/skills/` в корне проекта.

```bash
git clone https://github.com/NikGor/mergentheim-1513.git
mkdir -p my-project/.claude/skills
cp -r mergentheim-1513/.agents/skills/fachwerk-construction my-project/.claude/skills/
```

Учебную стену можно собрать сразу, порядок описан в [практикуме](.agents/skills/fachwerk-construction/references/workshop.md). Проект работает на Blender 5.3 и Godot 4.8.

## Что ещё здесь есть

- [docs/dev](docs/dev): руководства, на которые опираются скиллы.
- [art](art): скрипты, которыми построены дома, ворота, замок и мосты.
- [tools](tools): экспорт в игру, сборка города, проверки.

Это часть рабочего проекта. Модели, текстуры, карты, сканы старых видов и журнал работы остались у автора. Поэтому часть ссылок в текстах ведёт на файлы, которых тут нет, а скрипты сборки города целиком здесь не запустятся.

## Достоверность

Реконструкция смешивает источники, гипотезы и вымысел. В текстах они помечены буквами: **A** значит, что есть датированная опора, **B** обоснованное чтение с неполной геометрией, **C** реконструкция по аналогии, **F** вымысел. Для научной ссылки проверяй первоисточник.

## Происхождение

Тексты, скрипты и чертежи сделаны для проекта с помощью ИИ-агентов, часть текстур нарисована генератором изображений. На кадре города рельеф и привязка построек основаны на данных LGL-BW (2026), Datenlizenz Deutschland, Namensnennung, Version 2.0, www.lgl-bw.de, изменено.

## Лицензия

Код по лицензии [MIT](LICENSE), тексты и картинки по [CC BY 4.0](LICENSE-texts.md). Пользоваться и переделывать можно всем, с указанием автора.
