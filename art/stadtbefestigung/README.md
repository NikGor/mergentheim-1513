# Городские ворота, прясла и стенные башни

[Лист 18, до и после](../../archiv/werkstatt/steinbau/18-mauer.jpg) · [Западные ворота и передняя арка](#mühlwehrtor) · [Tower03](#tower03) · [Проверка](#воспроизвести)

## Два рукава Wachbach за Mühlwehrtor

[98, из ворот и с боевого хода](../../archiv/werkstatt/steinbau/98-wachbach.jpg) · [98б, новая печь и сушильные навесы](../../archiv/werkstatt/steinbau/98b-ziegelhof.jpg) · [Мостки, Obere Mühle и кирпичный двор](construction/wachbach.md) · [Состав пробы](wachbach.json)

Мостки и Obere Mühle приняты. Из Wachbach.blend на повторной пробе осталась одна строка `ziegelhof`. На первом переходе сохранить `muehlwehrtor_steg` из Bruecken.blend. Снимаем только две его серые подсыпки, у нового настила есть собственные съезды. Для вращения колеса потребуется [обёртка](construction/wachbach_drive.gd) после установки палитры. Для Burgstraße 7 обновить Pfarrstieg.blend без второй строки в списке.

## № 16 у замка и подъём к Pfarrgang

[97, оба места до и после](../../archiv/werkstatt/steinbau/97-muenzgang.jpg) · [Привязки, 13 торцов и проверка](construction/muenzgang.md)

Приняты [три строки Münzgasse](tower16.json) вместе и [подпорная стена с лестницей](pfarrstieg.json). Новый проход начинается на боевом ходу у № 16. На Münzgasse сохранилось 5,215 м между домом и башней, проезд воза проверен. Старую `SM_Stadtmauer` снимать целиком можно лишь при полном кольце с обоими новыми пряслами и проверенных торцах, как указано в памятке.

## Верх башен по гравюрам · D41

[95, две панорамы](../../archiv/werkstatt/steinbau/95-ring.jpg) · [96, шесть башен до и после](../../archiv/werkstatt/steinbau/96-tuerme.jpg) · [Ведомость, камеры и проверка](construction/engravers.md)

Для следующей сборки оставить состав и позиции восьмого выпуска. Обновить исходники из [sanzen.json](sanzen.json), [tower02.json](tower02.json), [tower06.json](tower06.json), [tower07.json](tower07.json), [tower17.json](tower17.json) и [tower19.json](tower19.json). Другой вид у шести башен и пяти затяжек в `curtain_sanzen_north`. У остальных секций из тех же файлов прежние сетки. Старые верхи сохранены внутри каждого blend как `Eighth_TowerNN_LOD0…2` без привязки к объектам. Mühlwehrtor остаётся на 20,80 м.

## Низкая южная стена и калитка · D44

[92, обмеры](../../archiv/werkstatt/steinbau/92-zwinger.jpg) · [93, две линии обороны](../../archiv/werkstatt/steinbau/93-zwinger.jpg) · [94, проход сторожа](../../archiv/werkstatt/steinbau/94-pforte.jpg) · [Гравюры, кадастр и координаты](construction/zwinger.md)

Из двора Oberes Tor пройти через открытую калитку в восточной стене. За грядкой справа видна заделанная щель. В конце тропа сходит на нет перед поворотом кладки к BurgSued. Вернуться можно только тем же путём. С дороги перед мостом видны оба пояса стен. Сверху лучше смотреть с восточного боевого хода у надвратной башни.

**Сборщику следующего выпуска.** Брать комплект вместе после приёмки. Пятый выпуск остаётся как есть.

1. Пересобрать существующий `oberes_tor_steg` из [Torzwinger.blend](Torzwinger.blend). Его [строка](torzwinger.json) та же. Новый проём, порог и створка входят в коллизию двора. Прежний GLB оставит проход закрытым.
2. Убрать из входного списка две строки [graben.json](../gruen/graben.json) с id `oberes_tor_steg_bank` и `burggassentor_steg_bank`. Вместо них взять строки с теми же id из [zwinger.json](zwinger.json). В копиях берегов трава освобождает проход. Остальные берега оставить как есть.
3. Из того же zwinger.json добавить `zwinger_01`…`zwinger_13` и `zwinger_beet`. Итого в файле 16 строк trial, с двором пересобрать 17, прирост 14. Новые прямые заданы как prop с одной точкой, масштабом 1 и собственной ориентированной коробкой. Это отдельная ось снаружи L60. Главные прясла, башни, `oberes_deck`, дороги и выемка рва прежние.

У наибольшей секции 5827 / 1393 / 84 треугольника, 6 / 4 / 1 материалов, COL 12. У двора 24916 / 5558 / 564, COL 384. [Генератор](zwinger.py) использует библиотеку материалов проекта, атлас трав и две сцены из [Graben.blend](../gruen/Graben.blend). Грядка Bed берётся из [Gruen.blend](../gruen/Gruen.blend). При изменении берегов заново получить обе подрезанные копии. При изменении земли пересчитать опоры, дёрн и порог. [Цель ImageGen](prompts.md) использована для сравнения.

### Повторить проверку D44

Из корня в Bash. `CITY` указывает на каталог с manifest.json и GLB принятого города, `GODOT_BIN` на Godot 4.8. Проверка читает соседей оттуда и собирает только участок от двора до замкового рва во внешней папке. Для отсечения треугольников покрытия нужен Shapely 2.1 из окружения макета.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
w=$(mktemp -d "$cache/work/zwinger-XXXXXX")
mkdir "$w/views"
python3 -B tools/build_city.py --inspect "$a/torzwinger.json" "$a/zwinger.json"
"$cache/venv/bin/python" -B "$a/construction/zwinger_ground.py" "$w"
for script in torzwinger zwinger; do
    tools/heavy.sh blender --factory-startup -b -t 2 --python-exit-code 1 -P "$a/$script.py" -- "$w"
done
"$cache/venv/bin/python" -B "$a/construction/zwinger_check.py" "$w" "$CITY"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$w/project/"
art/materials/run.sh install "$w/project"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --import
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --script res://zwinger.gd --quit-after 320
tools/gpu.sh "$GODOT_BIN" --path "$w/project" --resolution 1536x960 --max-fps 55 --script res://zwinger.gd --quit-after 650 -- "$w/views"
```

[Проверка GLB](construction/zwinger_check.py) меряет подошву с двух сторон, все 14 стыков и смыкание коробок. [Стенд](construction/zwinger.gd) выводит `D44 итог 0` при свободном проходе, закрытом восточном торце, исправном мосте и проезде воза только по основной дороге. В каталоге views остаются кадры осмотра и 13 кадров движения. После осмотра удалить свою временную папку.

## Burggassentor с мостом · 30.12.2026

[Форма 66](../../archiv/werkstatt/steinbau/66-form.jpg) · [73, LABW и вид с поля](../../archiv/werkstatt/steinbau/73-burggassentor.jpg) · [74, Burgstraße](../../archiv/werkstatt/steinbau/74-burgstrasse.jpg) · [75, площадка и мост](../../archiv/werkstatt/steinbau/75-vorburg.jpg) · [76, повтор с настила](../../archiv/werkstatt/steinbau/76-keilsteine.jpg) · [77, дом 13 и проход](../../archiv/werkstatt/steinbau/77-durchfahrt.jpg)

**Сборщику.** Включить обе принятые части вместе. Из [placement.json](placement.json) оставить без сдвига `gate_east`, `curtain_burgsued`, `curtain_burghof` и `curtain_burggraben`. Все четыре берутся из обновлённого [Burggassentor.blend](Burggassentor.blend). Вместо одной строки `burggassentor_steg` из [city.json](../bruecken/city.json) взять строку с тем же id из [vorburg.json](vorburg.json) целиком, статус accepted. Это [Vorburg.blend](Vorburg.blend), передний блок, мост и дальний домик на единой оси. Старый Burggassensteg одновременно не загружать. Вырезы, оба конца и ширина моста прежние. Улицы `burgstrasse` и `kapuziner` сохраняются. Южную замену по torzwinger.json оставить.

[78, кладка замка и St. Johannes](../../archiv/werkstatt/steinbau/78-muschelkalk.jpg) · [79, вид у двери до и после](../../archiv/werkstatt/steinbau/79-burgstein.jpg). Современные образцы помогают увидеть разницу между соседними камнями. Фрагменты на листе 78 обрезаны и уменьшены. Сверху — [Graben und Zwinger, 0004-Pano, Tilman2007](../../archiv/quellen/schloss/QUELLEN.md), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Снизу — [Münster St. Johannes, Außen 13, MJ200506](../../archiv/quellen/kirchen/QUELLEN.md), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Пара карт `rustica_color.png` и `rustica_normal.png` в общей библиотеке нужна только Burggassentor. Забрать обе с новой башней. Для повторной запечки из того же игрового файла после экспорта вызвать `tools/heavy.sh "$cache/venv/bin/python" -B "$a/construction/bake_rustica.py" "$w" "$w/project/gate_east.glb"`. Тёмный шов уже входит в запечённую карту. Ближе 2649 камней даны геометрией, с перевязкой на поворотах, более длинными нижними рядами и двумя подлатанными местами.

**Строителю замка.** Дверь на западной щеке закрыта. Наружный край коробки на X −3,40 в осях от городского порога башни, Y 0,41…1,68, низ +4,72, верх +6,83. Площадка со стороны замка доходит до грани башни. Её нет в поставке ворот. Вторая дверь открывает выход на площадку переднего блока над полевым сводом. Оба верхних прохода в модели заперты. Игрок и воз идут через открытые нижние створки.

Реконструкция C по [гравюре XVII века](../../archiv/quellen/steinbau/QUELLEN.md) и форме 66. На гравюре различимы щипец, скат, передний блок и переход к домику на другом берегу. Высоты, руст, пятна утраченной извести и устройство помоста условны. Источник геометрии моста — [пять осей опор и разбивка плах](../bruecken/timber.py). Материалы из общей библиотеки, [цель и сравнение](prompts.md) в игру не входят.

| Часть | LOD0 | LOD1 | LOD2 | COL |
|---|---:|---:|---:|---:|
| Burggassentor | 48 940 | 11 480 | 392 | 276 |
| Vorburg | 23 672 | 5 076 | 600 | 220 |

Стенд с рельефом и двумя улицами. Указать GODOT_BIN для Godot 4.8. Проверки включают 150 кадров механизма на каждом уровне, лучи по обеим кровлям, стык настила, оба борта и ход стены. В обоих направлениях проверяются капсула и воз с упряжью. Для одного прогона без кадров после импорта запустить через tools/heavy.sh с --headless, без аргумента папки кадров.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
w=$(mktemp -d "$cache/work/burggasse-XXXXXX")
mkdir "$w/views"
for script in gates vorburg; do
    tools/heavy.sh blender --factory-startup -b -t 4 --python-exit-code 1 -P "$a/$script.py" -- --east "$w"
done
tools/heavy.sh blender -b "$w/Burggassentor.blend" -t 4 --python-exit-code 1 -P "$a/construction/gate_check.py"
"$cache/venv/bin/python" -B "$a/construction/vorburg_check.py" "$w" --reference
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$w/project/"
art/materials/run.sh install "$w/project"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --import
tools/gpu.sh "$GODOT_BIN" --path "$w/project" --resolution 1536x960 --max-fps 55 --script res://vorburg.gd --quit-after 650 -- "$w/views"
```

## Oberes Tor с двором · 30.12.2026

[Две поправки к форме](../../archiv/werkstatt/steinbau/66-form.jpg) · [Южная дорога и LABW](../../archiv/werkstatt/steinbau/67-oberes.jpg) · [Двор](../../archiv/werkstatt/steinbau/68-hof.jpg) · [Повтор из внешней арки](../../archiv/werkstatt/steinbau/69-schwelle.jpg) · [Сравнение с домом 13 и проход](../../archiv/werkstatt/steinbau/70-gang.jpg) · [Откосы и двор после поправок](../../archiv/werkstatt/steinbau/71-laibung.jpg)

**Сборщику.** Из [placement.json](placement.json) сохранить `gate_south`, `curtain_oberost`, `curtain_oberwest`. Все три брать из обновлённого [OberesTor.blend](OberesTor.blend). Сохранить `oberes_deck` из [upper.json](../strassen/upper.json). Единственную строку `oberes_tor_steg` из [city.json](../bruecken/city.json) заменить целиком строкой с тем же id из [torzwinger.json](torzwinger.json). Строка принята после осмотра, статус accepted. Старый ObererSteg одновременно не загружать. Три остальные переправы остаются. Двор, передняя арка, сторожка, земля над рвом и настил входят в [Torzwinger.blend](Torzwinger.blend) с общей коллизией и началом на старой оси моста. Маршрут идёт по [gate_plan.axis](construction/gate_plan.py), в поле местная +Y башни. Стык стен с L60 и поворот за воротами заданы в плане 30 декабря.

Двор и высоты — реконструкция C по более поздней [гравюре LABW](../../archiv/quellen/steinbau/QUELLEN.md). Башня старше, внизу известь сошла до бута. По сторонам проезда два замкнутых кармана под открытые наружные створки. Из восточной сторожки видна дорога. Через три щели в передней стене проверяют оба края подъезда, через боковые — берега рва. В игре створки открыты. В Blender у внутреннего проезда сохранена проверка движения. Размеры в метрах от городского порога — карниз 17,15, конёк 22,20, ширина в свету 3,24 и 3,72, боковой сдвиг 2,85 к западу. Местные пролёты над лотком и оси прежних опор сохранены. Длина поперечных плах 4,40 м.

Проверка из корня без установки в общий выпуск. Нужен путь к Godot 4.8 в GODOT_BIN. Стенд показывает пять строк и рельеф, без остальной застройки. Для сравнения с домом 13 добавить к команде torzwinger_check.py аргумент --reference.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
w=$(mktemp -d "$cache/work/oberes-XXXXXX")
mkdir "$w/views"
for script in gates torzwinger; do
    tools/heavy.sh blender --factory-startup -b -t 4 --python-exit-code 1 -P "$a/$script.py" -- --south "$w"
done
tools/heavy.sh blender -b "$w/OberesTor.blend" -t 4 --python-exit-code 1 -P "$a/construction/gate_check.py"
"$cache/venv/bin/python" -B "$a/construction/gate_plan.py"
"$cache/venv/bin/python" -B "$a/construction/torzwinger_check.py" "$w"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$w/project/"
art/materials/run.sh install "$w/project"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --import
tools/gpu.sh "$GODOT_BIN" --path "$w/project" --resolution 1536x960 --max-fps 55 --script res://torzwinger.gd --quit-after 650 -- "$w/views"
```

## Сборка до листа 66 · запад и юг

В подсчётах этого раздела учтена только башня из west_lime.json. С листа 81 к каждому итогу добавляется [передняя арка](#mühlwehrtor).

Для запада приняты 14 строк. От исходного набора ниже отнять [schotten.json](schotten.json) и одну строку `gate_west` из [west.json](west.json). Остальные три строки западных ворот сохранить. Добавить [№ 8](tower08.json), [№ 10](tower10.json), [№ 7](tower07.json), [№ 18](tower18.json), [№ 6](tower06.json) и [светлый Mühlwehrtor](west_lime.json) целиком. Получится 40 строк вместе с прежними примыканиями. У № 8 теперь прямые грани, круглый ствол перенесён на № 10. Условное имя Schottenthurm остаётся за местом № 8. Старая пара Schottenthurm.blend и Tower08.glb описывает прежний выпуск. Для новой модели использовать Tower08.blend.

Южные № 19, 11, 12, 13 и их шесть прясел приняты. Включить tower19.json, tower11.json, tower12.json и tower13.json целиком, исключить только `curtain_tauberrain` из [luecken.json](luecken.json) в дополнение к заменам запада. Всего 49 строк. Порядок и измерения в [журнале](../../docs/handoffs/tasks/steinbau.md). [Генератор](westzug.py) и [проверка стыков](construction/westzug_check.py) работают во внешней папке.

### Север и восток · 30.12.2026

К 49 принятым строкам добавлены семь прясел из [№ 5](tower05.json), [№ 4](tower04.json) и [№ 17](tower17.json), сама № 17 и [два прясла у № 14](kreuzrain.json). Итого 59 строк `accepted`. В статусе `trial` остаются сами № 4 и 5 после правок и 12 строк востока из [№ 14](tower14.json), [№ 15](tower15.json), [№ 2](tower02.json), [№ 1](tower01.json). В пробе 73 строки и 23 замены. Замковый участок № 16 оставлен без правок. На берегу 37 наносов и 389 пучков осоки только на LOD0. Материалы и ячейка 7 из [сада](../gruen/graben.py). Общая сцена и геометрия рва не меняются.

При повторе передать генератору `westzug.py` после `--` путь к внешней папке и `5 4 17 KreuzRain 14 15 2 1`. Ключ `KreuzRain` создаёт два прясла, ключ `14` теперь создаёт саму башню с её участком. Для [проверки](construction/westzug_check.py) и [съёмки востока](construction/westzug_views.gd) добавить после остальных аргументов `--east`. Для крупных планов листа 56 при съёмке передать `--details`. После сборки [проверке кровель](construction/roof_rays.py) передать рабочую папку и путь к `game/assets/city` выпуска. Для [прохода](construction/westzug_walk.gd) достаточно рабочей папки.

[Север до правок](views/westzug/nord.jpg) · [кровли и узлы](../../archiv/werkstatt/steinbau/56-dach.jpg) · [цель](../../archiv/werkstatt/steinbau/57-ostziel.jpg) · [восток с поля](../../archiv/werkstatt/steinbau/58-ost.jpg) · [с хода](../../archiv/werkstatt/steinbau/59-gang.jpg) · [юг по LABW](../../archiv/werkstatt/steinbau/60-labw.jpg) · [три уровня востока](views/westzug/ost.jpg).

## Выпуск 20261229-083219

Сборщику нужны [placement.json](placement.json), [west.json](west.json), [sanzen.json](sanzen.json) и [schotten.json](schotten.json). В них 22 строки accepted, восемь замен, тринадцать срезов стены и отдельно стоящая западная каморка. У четырёх ворот, тринадцати прясел и трёх стенных башен задан общий `house_tone` 0,899. Каморкам оставлен тон по координатам. Для продолжений стен добавляется [luecken.json](luecken.json), пять прясел и две вставки приняты. Контроль первых двух таблиц без установки из корня проекта:

```bash
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work/steinbau"
out=$(mktemp -d "$cache/work/steinbau/check-XXXXXX")
"$cache/venv/bin/python" -B art/stadtbefestigung/construction/game.py both "$out"
```

## Marktbrunnen у ратуши

[Лист 37](../../archiv/werkstatt/steinbau/37-brunnen.jpg) · [Ракурсы Godot](views/brunnen/) · [Цели и запросы](prompts.md) · [Исходник](Marktbrunnen.blend) · [Генератор](brunnen.py) · [Строка для сборщика](brunnen.json).

Подключить brunnen.json вместе с [площадью](../strassen/markt/city.json) и [утварью](../geraete/placement.json). Строка well_06 типа complex заменяет только SM_well_06. В gear_well осталось восемь точек. Центр (12, −6), пол +0,032 м. Основание уходит до −1,51 м относительно центра. На месте глухой коллизии короба персонаж не проваливается в шахту. У камня для вёдер и рукояти свои объёмы. Желоб ниже шага, идёт к восточному ручью с южной стороны мостка. Земля, подковы и грязь у колодца взяты из Marktplatz. Карту грунта не менял.

[H110, Herlin 1466](../../docs/history/stadtbild.md#herlin) даёт тип C. Конкретное место F. Это квадратный колодец с каменной горловиной 1,25 м и четырьмя стойками, без статуи Milchling. Размеры, шатёр из дранки, простой вал с рукоятью, сток и следы работы по аналогии. Короб перевязан в двух рядах. Подставка +0,206 м, край +0,805 м, ось +1,530 м, навершие +3,001 м. У переднего камня выемка 34 мм, у подставки потемневшие от воды камни. Ширина горловины 790 мм, ведра 314 мм. При подъёме ведра на 16 см низ проходит на 12 мм выше края, дужка остаётся ниже нижней касательной намотки на 157 мм. Поза неподвижная, без анимации. Материалы из общей палитры. На экспортированных уровнях 5672 / 1342 / 1020 треугольников, 7 / 7 / 4 поверхности, COL 36.

Внешняя проверка из корня проекта. Подготовить a, cache и пустую w как у Sanzenbachsthurm. CITY — путь к game/assets/city выпуска с ратушей, Markt 4, Markt 8 и gear_well. Запустить

```bash
tools/heavy.sh blender -t 4 -b --factory-startup --python-exit-code 1 -P "$a/brunnen.py" -- "$w"
"$cache/venv/bin/python" -B "$a/construction/brunnen_check.py" "$w" "$CITY"
cp "$a"/construction/{brunnen,luecken}.gd art/strassen/markt/finish.gd "$w/city/"
```

Далее как у Sanzenbachsthurm начиная с project.godot, оба запуска с --script res://brunnen.gd. В [проверке](construction/brunnen_check.py) маршрут Burgstraße взят из [пробы улицы](../strassen/markt/check.py). Проверяются оба кузовных габарита шириной 2,40 м и дышло. Для новой редакции рынка каждый раз брать пустой каталог.

## Этюд № 7

[Лист 38](../../archiv/werkstatt/steinbau/38-weyprecht.jpg) · [Обмер](construction/seven_check.py) · [Этюд Godot](construction/seven.gd).

H06, Hartmann и Paulus, 1880, B 1, с. 321–322. В списке башен, ещё стоявших с внутренней стороны стены к 1790 году и позднее, читается Weyprechtsthurm. Год постройки и форма не даны. Привязка имени F. Прямоугольник 4 × 3,30 м и открытая площадка высотой до 10 м по L60, C. В пробе тыл внизу замкнут. Выше идёт сквозной ход, с него по лестнице можно подняться к люку. Со стороны города на площадке перила, с остальных трёх сторон каменный бруствер. Для стока воды предусмотрен выпуск над рвом.

Сдвиг к полю на 1,60 м оставляет наружную грань в плоскости прясла. Центр (−212,118 / −90,187), от конца SchottenNord через (−224 / −55,5) и (−214 / −87,5) до южной щеки 63,223 м. Обе улицы показаны с ближайших точек их осей. На листе только проверка формы. Серая стена на стенде скрыта целиком, примыкающие участки показаны в упрощении. Ни L60, ни сборка не изменены.

```bash
"$cache/venv/bin/python" -B "$a/construction/seven_check.py" "$w/city"
cp "$a/construction/seven.gd" "$w/city/"
tools/gpu.sh "$GODOT_BIN" --path "$w/city" --resolution 1320x1000 --script res://seven.gd --quit-after 150 -- "$PWD/game/assets/stadt.glb"
```

## Примыкания у трёх мостов

[Лист 36](../../archiv/werkstatt/steinbau/36-luecken.jpg) · [Кадры Godot](views/luecken/) · [Исходник](Luecken.blend) · [Семь строк](luecken.json) · [Проверка](construction/luecken_check.py).

Включать вместе с placement и [размещением замка](../schloss/placement.md). У Schloßthor до первых поворотов уже стоят schloss_return_1, schlosswehrgang и schloss_return_0. На отдельном стенде улиц эти модели не загружены. Две узкие вставки занимают только швы у башни. С северной стороны раствор продолжает сечение хода с парапетом, с южной заканчивается под накрывным камнем. Внешний проезд не меняется.

| Продолжение | Сосед | Длина, м | LOD0 | LOD1 | LOD2 | COL |
|---|---|---:|---:|---:|---:|---:|
| TauberRain | OberOst до № 13 | 35,441 | 8480 | 2004 | 232 | 408 |
| GerberRain | OberWest | 40 | 10064 | 2436 | 268 | 480 |
| GrabenRain | BurgSued | 40 | 9664 | 2292 | 268 | 456 |
| HofRain | BurgHof до конца линии | 33,140 | 2292 | 312 | 24 | 12 |
| AueRain | BurgGraben | 40 | 3072 | 384 | 24 | 12 |
| FugeNord | SchlossWalk | — | 60 | 60 | 36 | 36 |
| FugeSued | SchlossReturn0 | — | 24 | 24 | 24 | 12 |

Трассы по L60. Сечение и последовательность починок гипотетические. Возраст, места вычинок, заложенных бойниц и просадки крыши заданы по расстоянию от начала пути в [генераторе](luecken.py). У замковых оград только накрывная черепица. У настилов напуск коллизии на соседний торец 2 мм, чтобы луч на стыке двух GLB не проваливался. Общие материалы, дополнительных карт нет.

Для повтора задать CITY как путь к game/assets/city собранной прогулки с тремя воротами, замковыми стенами и мостами. Подготовить a, cache и пустую w по инструкции Sanzenbachsthurm ниже. Вместо sanzen.py и sanzen_check.py выполнить

```bash
tools/heavy.sh blender -t 4 -b --factory-startup --python-exit-code 1 -P "$a/luecken.py" -- "$w"
"$cache/venv/bin/python" -B "$a/construction/luecken_check.py" "$w" "$CITY"
cp "$a/construction/luecken.gd" "$w/city/"
```

Далее повторить блок Sanzenbachsthurm с подготовки project.godot, сохранив sanzen.gd как родительский скрипт. В обоих вызовах с --script указать res://luecken.gd.

## Schottenthurm и примыкание к WestNord

[Форма и сравнение](../../archiv/werkstatt/steinbau/32-schotten.jpg) · [Улица](../../archiv/werkstatt/steinbau/34-schotten.jpg) · [Ход](../../archiv/werkstatt/steinbau/35-steg.jpg) · [Кадры Godot](views/schotten/) · [Исходник](Schottenthurm.blend) · [Башня в GLB](Tower08.glb) · [Две строки сборщика](schotten.json).

К [west.json](west.json) добавить обе строки. Вторая продолжает WestNord от (−232,921 / −18,131) на 9,947 м, в том числе 2,52 м за поворотом (−232 / −25,5). В первой строке tower_08 заменяет SM_turm-8. Для привязки круглого объёма выбран тип complex с явным началом на городской стороне в 2 м от оси башни. Высотный ноль взят на оси стены. От исходного [листа](prompts.md) ствол сдвинут на метр к полю. Центр (−230,614 / −22,077), до оси стены 1,80 м. Общая стена толщиной 1,60 м принимает метр ствола. Серый L60 сохранён.

В списке H06, B 1, с. 321–322 башни стоят внутри стены. Имя на этом месте F. Связь со стеной, размеры и устройство C. Диаметр 4 м, у подошвы 4,15 м, карниз на +10,46 м. Черепица в 25 рядах с глиняным колпаком на +14 м. Глухой низ. Ход на +4,72 м проходит под подхватом, с него два марша по семь ступеней выводят на пост через площадку +6,03 м. Пост тесный, над пролётом оставлен проём. Внизу видны тычки по обеим сторонам примыкания и переложенный городской участок. Карты из общей библиотеки, раскладка кладки по окружности. Геометрия своя, эталон генератора остался только на листе.

| Узел | LOD0 | LOD1 | LOD2 | COL |
|---|---:|---:|---:|---:|
| Tower08 | 23 456 / 5 | 5 784 / 3 | 312 / 2 | 400 |
| SchottenNord | 2 032 / 4 | 360 / 3 | 80 / 2 | 216 |

Числа до обработки кромок. Повторить команды для № 9 ниже в отдельном каталоге. В именах генератора, Python-проверки и обоих запусков Godot заменить `sanzen` на `schotten`. В команду копирования скриптов включить все три файла `"$a"/construction/{schotten,sanzen,delivery}.gd`. Обе камеры стоят на прежних точках улицы с листа 32, после сдвига расстояния до башни изменились.

## Sanzenbachsthurm и стена у Ochsengasse

[Форма](../../archiv/werkstatt/steinbau/27-form.jpg) · [С улицы и цель](../../archiv/werkstatt/steinbau/29-stadt.jpg) · [Узлы](../../archiv/werkstatt/steinbau/30-gang.jpg) · [Кадры Godot](views/sanzen/) · [Исходник](Sanzenbachsthurm.blend) · [Экспорт башни в GLB](construction/engravers.md#как-повторить-проверку) · [Три строки сборщика](sanzen.json).

Подключать вместе с [west.json](west.json). Башня tower_09 заменяет SM_turm-9. Прясла curtain_sanzen_north и curtain_sanzen_south вырезают участок SM_Stadtmauer от южного торца curtain_west_south у (−222,373 / 27,678) до (−199 / 64,5). В таблице каждая секция идёт с юга на север, по правилу «город справа». На биссектрисе у (−212 / 46,5) настил непрерывен. Общий тон 0,899. Основание башни 5 × 4 м, центр на (−209,661 / 44,945), в GLB начало на городском пороге. Стену экспортирует сборщик из того же исходника.

На уровне LOD0 в каждое прясло входит один низкий пучок SM_Tuft_Plant_LOD0 из [общего набора](../gruen/Gruen.blend). Сырость задана в Wear.B, накладки обмазки сняты с обеих секций. Щит под каморкой набран из MAT_Board с продольным направлением волокон. [После снятия обмазки](../../archiv/werkstatt/steinbau/33-but.jpg).

Имя и направление у конца улицы B по H04 с. 183 и H06 с. 321–322. Привязка, облик и перестройки C. [Ближайший аналог](evidence.md) — Schweinehirtenturm в Röttingen. Неизвестно, как был заполнен тыл в 1513 году. После сверки с Мерианом каменная полевая грань идёт до карниза +14,40 м. Над двумя узкими щелями оставлена пара окон. Короткий конёк на +18,56 м. В город открывается низ, из него два марша с поворотом на +2,51 м выводят к ходу +4,72 м. Третий поднимается на пост. Облик отличается от Tower03 положением лестницы и открытым низом. Контраст тёмных нижних камней и более мелкой верхней кладки обозначает два приёма работы. Светлая распорка вместо старой F. Образец, цель и права на фото описаны в [пробах](prompts.md).

| Узел | LOD0 | LOD1 | LOD2 | COL |
|---|---:|---:|---:|---:|
| Tower09 | 34 044 / 10 | 8 652 / 6 | 1 036 / 4 | 264 |
| SanzenNord, 21,494 м | 4 122 / 5 | 1 032 / 3 | 188 / 2 | 300 |
| SanzenSued, 22,204 м | 4 486 / 5 | 1 092 / 3 | 164 / 2 | 264 |

Числа — треугольники и разные материалы, до общей обработки кромок. Воспроизведение из корня во внешнем рабочем каталоге. В первом запуске Godot капсула проверяет опору, пересечения и движение в обе стороны, затем идёт сам Walker с параметрами из игры. Во втором снимаются кадры. Земля, обрезанная стена и прясло у ворот берутся из макета и сборки. Остальные дома видны только на улице. Для ближних видов мир вокруг башни скрыт.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work/steinbau"
w=$(mktemp -d "$cache/work/steinbau/sanzen-XXXXXX")
tools/heavy.sh blender -t 4 -b --factory-startup --python-exit-code 1 -P "$a/sanzen.py" -- "$w"
"$cache/venv/bin/python" -B "$a/construction/sanzen_check.py" "$w"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/city/project.godot"
cp art/light/{day.tscn,summer.tres,clouds.jpg} "$a"/construction/{sanzen,delivery}.gd "$w/city/"
mkdir -p "$w/city/player" "$w/city/ui/map"
cp game/player/{landing.gd,walker.gd,walker.tscn} "$w/city/player/"
cp game/ui/map/map_data.gd "$w/city/ui/map/"
if test -f game/ui/map/map.json; then cp game/ui/map/map.json "$w/city/ui/map/"; fi
art/materials/run.sh install "$w/city"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/city" --import
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/city" --script res://sanzen.gd --fixed-fps 60 --quit-after 22000
tools/gpu.sh "$GODOT_BIN" --path "$w/city" --resolution 1440x1016 --script res://sanzen.gd --quit-after 600 -- "$w" "$PWD/game/assets/stadt.glb"
```

## Oberes Tor и Burggassentor

Ниже порядок прежней сдачи до переделки двора и восточного моста. Обе текущие замены указаны в начале документа.

[Руст и доски после правки](../../archiv/werkstatt/steinbau/25-boss.jpg) · [Два образца и виды с мостов](../../archiv/werkstatt/steinbau/21-tore.jpg) · [Камень с 2 м](../../archiv/werkstatt/steinbau/22-stein.jpg) · [На стену](../../archiv/werkstatt/steinbau/23-gang.jpg) · [Свет и уровни](../../archiv/werkstatt/steinbau/24-stufen.jpg) · [Обмер и источники](construction/pair.md#лист-20)

| Порог | Башня | Примыкания из того же файла | LOD0 / 1 / 2 |
|---|---|---|---|
| gate_south | [OberesTor.blend](OberesTor.blend) · [GLB](OberesTor.glb) | curtain_oberost, curtain_oberwest | 17 016 / 8 234 / 404 |
| gate_east | [Burggassentor.blend](Burggassentor.blend) · [GLB](Burggassentor.glb) | curtain_burgsued, curtain_burghof, curtain_burggraben | 40 398 / 10 458 / 560 |

В [placement.json](placement.json) семь новых строк в конце, статус trial. Включать вместе с двумя мостами из art/bruecken/city.json и настилом art/strassen/upper.json. Ворота заменяют SM_oberes-tor и SM_burggassentor. Последние два среза у Burggassentor приходятся на замковую ограду без хода. Оси L60 не изменились. Проезд в свету 3,24 м, у серой коробки 3,10 м. У Burggassentor вблизи видны отдельные горбы с [MAT_Boss](../materials/README.md), на LOD1 и LOD2 ряды и щели запечены в MAT_Rustica. [Лист 26](../../archiv/werkstatt/steinbau/26-fern.jpg) показывает смену уровней с дороги за мостом. Городская дверь на стене закрыта, проход через неё и управление створками в игре отсутствуют. В Blender движение на кадрах 1–150. Все размеры и устройство — реконструкция C.

Повтор во внешней папке из корня проекта. Задать GODOT_BIN для Godot 4.8. Проверка открывает временные сцены, вырезает старую стену по данным сборщика и читает рельеф, без установки в прогулку.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work/steinbau"
w=$(mktemp -d "$cache/work/steinbau/pair-XXXXXX")
tools/heavy.sh blender -t 4 -b --factory-startup --python-exit-code 1 -P "$a/gates.py" -- "$w"
for k in OberesTor Burggassentor; do
    tools/heavy.sh blender -t 4 -b "$w/$k.blend" --python-exit-code 1 -P "$a/construction/gate_check.py"
done
"$cache/venv/bin/python" -B "$a/construction/gate_delivery.py" "$w"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/city/project.godot"
cp art/light/{day.tscn,summer.tres,clouds.jpg} "$a/Hadertor.glb" "$a/construction/delivery.gd" "$w/city/"
art/materials/run.sh install "$w/city"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/city" --import
tools/gpu.sh "$GODOT_BIN" --path "$w/city" --resolution 1440x1016 --max-fps 60 --script res://delivery.gd --quit-after 660 -- "$w"
```

## Hadertor

**Северный въезд · 30.12.2026 · accepted для сборки.** [86, Мериан и север](../../archiv/werkstatt/steinbau/86-hadertor.jpg) · [87, из города](../../archiv/werkstatt/steinbau/87-haderstadt.jpg) · [88, слои побелки](../../archiv/werkstatt/steinbau/88-haderkalk.jpg) · [89, застава](../../archiv/werkstatt/steinbau/89-haderschranke.jpg) · [90, движение и уровни](../../archiv/werkstatt/steinbau/90-haderfahrt.jpg) · [91, план и отражения](../../archiv/werkstatt/steinbau/91-haderplan.jpg).

**Сборщику.** Брать строки accepted из [placement.json](placement.json) целиком. У [Hadertor.blend](Hadertor.blend) теперь семь узлов. Пересобрать gate_north, tower_03 и новый hader_sperre из одной версии. Порог, угол и house_tone 0,899 у башни прежние. Три прясла и gate_north_keeper по сетке совпадают с прежним выпуском. Мост hadertor_steg приходит из art/bruecken/city.json. У шлагбаума собственный COL и одна точка (54,759118 · −252,923663 · −0,899953), поворот вокруг Y −28,112062°. Ставить один раз. В игре он поднят на 76° и неподвижен. У ворот в Blender 150 кадров с засовом, при выпуске берётся открытый кадр 1. Башня № 3 в том же файле, опустил накосные ноги, нарожники и кромочные доски на 66 мм под старый скат.

**Основание.** [Лист 66](../../archiv/werkstatt/steinbau/66-form.jpg) задаёт карниз +17,40 м и конёк +22,60 м при основании 6,40 × 7,00 м. Отношение высоты до карниза к ширине 2,72. На [гравюре Мериана](../../archiv/quellen/steinbau/QUELLEN.md) видны западный щипец и короткая полувальма. На [северном виде с Ketterberg](../../docs/history/ansichten/mergentheim.md#вид-jl-501-nr-46-чтение-координатора-30122026-0146) ствол светлый, с рядами окон. Оба свидетельства позднее игровой даты. На 86 в ракурсе с холма показана игровая модель. Газетная копия StAL JL 501 Nr. 46 доступна только для просмотра. Воспроизведено направление от (180, −875), высота камеры условна. Щипец, ряды окон и отделка относятся к реконструкции C. Выбор шлагбаума, устройство противовеса и место закладки у моста условны. Указание на большой подъёмный мост относится к 1707 году. Устройство подъёма на 1513 год неизвестно.

**Путь и обзор.** Плюс Y внутри модели ведёт к реке. Просвет 3,10 × 4,40 м. С наружного конца настил отклоняется от продольной оси ворот к востоку на 2,97 м. На пороге сторожки сохранился ANCHOR_place__gate_north. С открытого западного хода путь ведёт под свод боковой двери к поперечному настилу и к лестнице восточного прясла. Изнутри рядом с городской аркой осталась прежняя низкая закладка. На полевой стороне узкая щель 19 × 72 см от +9,65 м смотрит на ближний конец моста. Рядом на том же уровне старое отверстие заложено и заново побелено. Выше, от настила +11,86 м, два малых проёма смотрят по сторонам дороги. Их высота 76 и 80 см принята по высоте глаза над настилом для проверки рядов северного вида. Точных размеров источник не даёт. На +14,25 м пост вынесен на 23 см к полю и городу, на 24 см к бокам. В фасаде по одному глазку между крестами. Окна под щипцами сдвинуты к стойке. В игре доступна прежняя коллизия боевого хода. Верхние лестницы служат для показа устройства.

| Узел | LOD0 | LOD1 | LOD2 | COL |
|---|---:|---:|---:|---:|
| Hadertor со створками | 44 468 | 11 382 | 1 196 | 384 |
| Hadersperre | 936 | 780 | 128 | 128 |
| Tower03 | 7 792 | 1 916 | 664 | 192 |

**Проверка.** Стенд из 11 узлов включает дорогу, мост и основание города. CITY указывает на game/assets/city принятой сборки с соседними моделями. Снимки показывают границы стенда. Для сравнения с прежним выпуском снять отдельную серию через hader_check.py с --before и без --blend. Этот режим берёт из CITY также старые ворота. Генератор пишет только семь строк своего участка. Остальные строки общего placement.json сохраняются.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
w=$(mktemp -d "$cache/work/hader-XXXXXX")
mkdir "$w/views"
tools/heavy.sh blender --factory-startup -b -t 4 --python-exit-code 1 -P "$a/build.py" -- "$w/Hadertor.blend" --manifest "$w/placement.json"
tools/heavy.sh blender --factory-startup -b "$w/Hadertor.blend" -t 4 --python-exit-code 1 -P "$a/check.py" -- --glb "$w/models"
"$cache/venv/bin/python" -B "$a/construction/hader_check.py" "$w" --city "$CITY" --blend "$w/Hadertor.blend"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$w/project/"
art/materials/run.sh install "$w/project"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --import
tools/gpu.sh "$GODOT_BIN" --path "$w/project" --resolution 1536x960 --max-fps 55 --script res://hader.gd --quit-after 900 -- "$w/views"
for lod in 0 1 2; do
    tools/heavy.sh "$cache/venv/bin/python" -B .agents/skills/fachwerk-construction/scripts/accept.py "$w/project/gate_north.glb" --lod "$lod" --passport "$w/hader_depths.json" --openings "$w/hader_openings.csv"
done
```

[Промпты и сравнение](prompts.md). В игре только геометрия собственной работы и общие материалы проекта. На 86 фрагмент Мериана ×3 из издания 1656 года, общественное достояние. На 91 уменьшен и обрезан [Jakobstor Röttingen 20210603 493.jpg](https://commons.wikimedia.org/wiki/File:Jakobstor_R%C3%B6ttingen_20210603_493.jpg), © Tilman2007, Wikimedia Commons, 03.06.2021. Лист 91 опубликован по [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

### Предыдущий вид · 29.12.2026

**Hadertor V · 29.12.2026 · trial** · [Предыдущая версия, четыре пары с натурой](../../archiv/werkstatt/steinbau/13-hadertor.jpg) · [Принятый лист 12](../../archiv/werkstatt/steinbau/12-wache.jpg) · [План путей](construction/defence.md#лист-12) · [build-gate](../../.agents/skills/build-gate/SKILL.md)

[Игровой GLB ворот](Hadertor.glb) · [Сцена Blender с примыканиями и движением](Hadertor.blend) · [Первые шесть строк сборки](placement.json) · [Как проверить](#воспроизвести) · [Источники](evidence.md).

![Городской подход к воротам в Godot](views/approach.jpg)

Ворота 6,40 × 7,00 м. От порога до карниза 17,40 м, до конька 21,60 м. Проезд между двумя круглыми арками 3,10 × 4,40 м. Габариты и устройство утраченной башни — гипотеза C. Каморка и её порог остались на прежнем месте. От скамьи под окном можно подняться по наружной лестнице на восточный крытый ход, пройти в боковую дверь, подняться вдоль свода и спуститься на открытый западный ход. На поле смотрят щель 18 × 72 см и верхнее отверстие 44 × 47 см с расширением внутрь. Со стороны города два источника света 56 × 76 см на разных этажах.

Камень доходит до угла без ступенчатой накладки. Образец рядов — [Würzburger Straße / Kapuziner Straße](../../docs/history/denkmale/README.md#lad-102557542). Слева от арки из города заложена щель у прежнего места наблюдения в щеке. После переноса поста в каморку отверстие забрали мелким местным бутом. Выше остались глухие гнёзда пальцев лесов. Обе причины условны, D32. Износ у земли, сажа под сводом и потёки от свеса заданы локально.

| Камера Godot | Снимок для сверки | Что видно хуже или иначе |
|---|---|---|
| [С моста](views/field.jpg) | [Jakobstor, поле, 02](../../archiv/quellen/steinbau/foto/02-jakob-feld.jpg) | Щель в тени теряется с дальнего конца моста. Камень ровнее по цвету, переход к грунту резче. |
| [Из города](views/approach.jpg) | [Jakobstor, город, 03](../../archiv/quellen/steinbau/foto/03-jakob-stadt.jpg) | Оставлен каменный тыл листа 12. Современное заполнение проёма фахверком не перенесено. |
| [Из проезда](views/vault.jpg) | [Rothenburger Tor, Dinkelsbühl, G1004](../../archiv/quellen/steinbau/foto/G1004.jpg) | Взято соотношение тени и света у выхода. Арка круглая, на стенде за ней нет улицы. |
| [По ходу](views/walk.jpg) | [Rödertorturm, Rothenburg, G068](../../archiv/quellen/steinbau/foto/G068.jpg) | Западный участок открыт, городской край справа. Крытый участок виден [от лестницы](views/wall.jpg). |

Слева на листе 13 четыре уменьшенных фото © Tilman2007, Wikimedia Commons, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Адреса и даты в [02 и 03](construction/comparison.md) и [G068 и G1004](construction/defence.md#фотографии). Лист распространяется на тех же условиях. В игру снимки не включены.

| Часть | LOD0 | LOD1 | LOD2 |
|---|---:|---:|---:|
| Ворота с открытыми створками, треугольники / материалы | 32 420 / 9 | 6 728 / 5 | 728 / 4 |
| Башня | 7 792 / 5 | 1 916 / 3 | 664 / 3 |
| Каморка | 3 472 / 8 | 1 584 / 6 | 752 / 4 |
| Самая плотная секция стены, на метр | 373,42 / 6 | 67,22 / 3 | 9,53 / 2 |

У каждой части собственный COL. Ворота и прясла в осях городского порога. У башни и каморки собственные пороги, при экспорте преобразование снимается через Origin. Для этих двух повёрнутых корпусов указан вид `complex`. Стандартный обмер `tower` берёт прямоугольник по мировым осям серой коробки. [Проверка](construction/fit.py) независимо сопоставляет все четыре угла каждого корпуса с текущим L60 и все звенья стен с его осью. Прежняя схема 19 + 4 остаётся учебным материалом.

[Общий вид](views/ensemble.jpg) · [каморка](views/keeper.jpg) · [ход и лестница](views/wall.jpg) · [с поля](views/field.jpg) · [на выходе](views/move76.jpg) · [по мосту](views/bridge9.jpg). На стенде Godot 4.8 с общими материалами и летним светом открытие и запор проверены на LOD0. Площадка вокруг временная. На стенде стоит HadertorSteg. В GLB сборщика створки открыты и зафиксированы. В игре подмена макета ещё не выполнялась. Прясла 6,600 + 27,868 + 15,532 м. У западного плеча Tower03 оставлены 1,60 м открытого настила с поручнем.

В Godot на стенде проверены 178 участков капсулы 0,62 × 1,85 м, в том числе наружная лестница, обе двери и два внутренних марша. Через ворота и мост прошёл габарит воза 2,40 × 2,35 м в 321 положении, 2 889 лучей, наибольшая разность соседних отметок 14,95 мм. В Blender на каждом уровне проверены 150 кадров, в 522 точках над полом и ступенями свободно от 2,060 м. Проверка движения использует наклонные коллизии маршей. Прыжки, движение персонажа с управлением и доступ на приставные лестницы вверху не проверялись.

### Кладка и проверка света

В каждой ближней дуге 33 клина, у каждого два участка кривой и заглублённый шов. Разбивка ряда и смещение рисунка не зависят от соседних участков. Камни угла заходят на смежную грань. Подкосы стоят на том же буте. У длинных стоек середина кромки отходит на 1–3,5 мм в плоскости лица, концы остаются на месте. Выступ угловых камней 10–25 мм. Общий шаг скругления не применялся. [Заложенное отверстие](views/repair.jpg) видно слева у порога из города. У земли меняется высота полосы брызг.

У [закладки на западе](views/west/repair.jpg) светились боковые грани камней. Откосы теперь темнее и мельче, забутовка заходит за края. На [дуге](views/vault.jpg) под венцом прежде шла равномерная разбивка, хотя сверху лежали неравные клинья. Теперь контуры следуют одним точкам, постель заходит под кольцо на 12 мм. На каждых воротах проверяются 178 лучей по кромкам забутовки и 256 по швам обеих дуг. Внизу [у порога](views/corner.jpg) смещение торца за высоту камня не превышает 3 мм. UV в метрах проверяются по площади треугольников.

Свет опубликованной прогулки — [day.tscn](../light/day.tscn) с summer.tres. На стенде удалена подмена неба, энергии солнца, подсветки и SSAO. Для изолированной проверки одной камеры снята та же стена с одинаковым тоном и разным светом. На [листе 18](../../archiv/werkstatt/steinbau/18-mauer.jpg) это пятая пара. Медианы каналов sRGB до JPEG, координаты от левого верхнего угла. Для Y′ веса 0,2126 / 0,7152 / 0,0722.

| Кадр и участок | RGB | Y′ |
|---|---|---:|
| [Фото 02](../../archiv/quellen/steinbau/foto/02-jakob-feld.jpg), (133,240)–(260,314) | 140/125/103 | 126,7 |
| Прежний свет, тон 0,899, (870,386)–(1080,472) | 149/139/124 | 139,9 |
| [Hadertor](views/approach.jpg), та же точка и тон, свет прогулки | 138/125/106 | 126,5 |
| [Mühlwehrtor](views/west/ensemble.jpg), солнце сбоку, (1016,390)–(1110,630) | 155/142/120 | 143,3 |

На севере разница с 02 по каналам 2/0/3. На западном участке солнечное лицо развёрнуто иначе, светлее на 15/17/17 и выходит за допуск 6. В тени [с моста](views/west/field.jpg) при прежнем тоне по координатам −0,826 было 59/60/62, при общем тоне стало 69/65/59 на (862,431)–(1080,524). Карты и шейдер общие, отдельной окраски под камеру нет.

## Mühlwehrtor

### Въезд с моста · 30.12.2026

[80, цель до отделки](../../archiv/werkstatt/steinbau/80-muehlziel.jpg) · [81, Мериан и вид с поля](../../archiv/werkstatt/steinbau/81-muehlwehrtor.jpg) · [82, известь и камень](../../archiv/werkstatt/steinbau/82-muehlkalk.jpg) · [83, арка и пост](../../archiv/werkstatt/steinbau/83-muehlposten.jpg) · [84, из города](../../archiv/werkstatt/steinbau/84-muehlstadt.jpg) · [85, три уровня и проход](../../archiv/werkstatt/steinbau/85-muehlfahrt.jpg)

**Сборщику.** Брать [west_lime.json](west_lime.json) целиком. В [MuehlwehrtorKalk.blend](MuehlwehrtorKalk.blend) теперь два узла. Башня `gate_west` занимает прежнее место `SM_muehlwehrtor`. У передних ворот `gate_west_foregate` свой порог на грани башни, в 8 м к мосту. Дополнительного выреза нет. Из [west.json](west.json) оставить только `gate_west_keeper`, `curtain_west_south` и `curtain_west_north`. Мост `muehlwehrtor_steg` из [набора мостов](../bruecken/city.json) и [подход с улицы](../strassen/muehlwehr/city.json) нужны по-прежнему. Очерёдность в `tools/vorschau/build.py` уже подходит.

[Мериан](../../archiv/quellen/steinbau/QUELLEN.md), Topographia Franconiae, издание 1656 года, таблица между с. 60 и 61, фрагмент 1139,1590 размером 166 × 270. На [листе 66](../../archiv/werkstatt/steinbau/66-form.jpg) разобраны односкатные передние ворота, две пары окон, кресты и единственное слуховое окно. Реконструкция C для июля 1513 года. Геометрия проездов, размеры полувальмы и устройство поста условны. Поверхности из общей библиотеки, [обе фотопробы](prompts.md) служат для сравнения.

В системе башни поле на +Y. От середины башни до оси моста 0,80 м к северу. Размер башни 8,50 × 8 м, карниз на 15,50 м, конёк на 20,80 м. Ширина передних ворот в свету 3,28 м, у башни 3,10 м. У тыла четыре прежних пролёта и четыре яруса с чередованием открытых окон. По решению к листу 66 высоты ярусов согласованы с пониженным карнизом, настил над аркой остаётся на 6,85 м.

| Часть | LOD0 | LOD1 | LOD2 | COL |
|---|---:|---:|---:|---:|
| Muehlwehrtor | 36 586 | 10 868 | 1 172 | 396 |
| Muehlvorbau | 4 134 | 824 | 92 | 96 |

Проверка из корня проекта в новой рабочей папке. Для сравнения городского входа задать `CITY` на `game/assets/city` принятого выпуска. Оттуда берутся только соседние игровые модели и прежняя башня для обмера. Оба новых узла экспортируются из проверяемого исходника. Без ключа `--city` соседи экспортируются из своих исходников. Команда с `--blend` проверяет новую генерацию, без этого ключа используется установленная модель.

```bash
a=art/stadtbefestigung
cache="${XDG_CACHE_HOME:-$HOME/.cache}/hohenlohe1380"
mkdir -p "$cache/work"
w=$(mktemp -d "$cache/work/muehl-XXXXXX")
mkdir "$w/views"
tools/heavy.sh blender --factory-startup -b -t 4 --python-exit-code 1 -P "$a/west.py" -- --lime "$w/MuehlwehrtorKalk.blend"
"$cache/venv/bin/python" -B "$a/construction/muehl_check.py" "$w" --city "$CITY" --blend "$w/MuehlwehrtorKalk.blend"
sed '/run\/main_scene/d' art/light/preview.cfg >"$w/project/project.godot"
cp art/light/{day.tscn,summer.tres,cloudy.tres,clouds.jpg} "$w/project/"
art/materials/run.sh install "$w/project"
tools/heavy.sh "$GODOT_BIN" --headless --path "$w/project" --import
tools/gpu.sh "$GODOT_BIN" --path "$w/project" --resolution 1536x960 --max-fps 55 --script res://muehl.gd --quit-after 900 -- "$w/views"
for lod in 0 1 2; do
    tools/heavy.sh "$cache/venv/bin/python" -B .agents/skills/fachwerk-construction/scripts/accept.py "$w/project/gate_west.glb" --lod "$lod" --passport "$w/west_depths.json" --openings "$w/west_openings.csv"
done
```

### Предыдущий вид · лист 17

[Лист 17, четыре пары](../../archiv/werkstatt/steinbau/17-west.jpg) · [Blender](Muehlwehrtor.blend) · [GLB](Muehlwehrtor.glb) · [Четыре строки сборки](west.json) · [Проба 15](prompts.md#западные-ворота--28122026)

![Вынос и примыкание южного прясла](views/west/ensemble.jpg)

Относительно оси моста до южного угла 5,05 м, до северного 3,45 м. При проезде 3,10 м остаются щеки 3,50 и 1,90 м. Корпус 8,50 × 8 м, карниз 20,20 м, конёк 25,60 м. На 1,24 м к мосту вынесен верхний пост на балках и подкосах. В дощатой обшивке три узкие щели с откидными досками. Четыре этажа тыла начинаются на 6,85 / 10,10 / 13,35 / 16,60 м. С юга от каморки можно подняться на открытый ход и через башню перейти на крытый северный. [Заложенная щель](views/west/repair.jpg) — прежнее место у полевой арки, условно перенесённое наверх после устройства выноса.

Датированного до июля 1513 года деревянного боевого яруса над полевой аркой не нашёл. Сверены [Röttingen](https://www.roettingen.de/index.php?id=216), [описания BLfD и фотографии по трём городам](construction/defence.md), в том числе Rothenburg D-5-71-193-194, -498 и Dinkelsbühl D-5-71-136-1, -100, -399. Дата каменного ствола или крытого хода не датирует доски выноса. [Merian, оттиск 1656](construction/comparison.md) даёт позднюю аналогию силуэта. Устройство, размеры и следы остаются C.

[Поле](views/west/field.jpg) · [город](views/west/approach.jpg) · [проезд](views/west/vault.jpg) · [южный ход](views/west/walk.jpg). Слева на листе 17 уменьшенные [08, 03](construction/comparison.md) и [G1004, G068](construction/defence.md) © Tilman2007, Wikimedia Commons. Весь лист под [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Над выносом свес до края черепицы 0,478 м. Короткий скат круче, конёк перенесён на 1,46 м к полю. С моста видны и стропильные концы, и скат. На стенде в проезде больше света, чем в G1004, за воротами нет домов. Тыл регулярнее 03.

| Часть, треугольники / материалы | LOD0 | LOD1 | LOD2 |
|---|---:|---:|---:|
| Ворота | 34 896 / 9 | 9 544 / 6 | 976 / 4 |
| Каморка | 3 472 / 8 | 1 584 / 6 | 752 / 4 |
| Южное прясло, 20 м | 4 308 / 5 | 708 / 2 | 120 / 1 |
| Северное прясло, 20 м | 6 092 / 6 | 1 152 / 3 | 160 / 2 |

Из корня запускай `art/stadtbefestigung/run.sh west-build` в новую рабочую папку. Для текущей сцены режим `west-check` повторяет обмер в Blender, сборку и приёмку фахверка. Режимы `west-physics` и `west-views` запускают стенд с Muehlwehrsteg. Статус обеих сборок trial. По 150 кадров на уровень, 178 участков капсулы, 321 сечение воза на стенд. В GLB створки открыты и зафиксированы.

## Tower03

[С поля](views/towfield.jpg) · [с хода к мосту](views/tower_entry.jpg) · [к бойнице](views/towpath.jpg) · [из города](views/tower.jpg) · [GLB](Tower03.glb) · [исходник в северной сцене](Hadertor.blend) · [образец 05](../../archiv/quellen/steinbau/foto/05-mauer-west.jpg).

Внешний контур ствола по L60 5 × 4 м, карниз на 10,80 м, верх на 14 м. Гипотеза C с [листа 12](../../archiv/werkstatt/steinbau/12-wache.jpg). К стволу со стороны рва прилегает полоса стены шириной 1,60 м. Ход идёт под общим верхним постом. Внизу щель 18 × 66 см прорезана в парапете, выше проём 40 × 46 см смещён к другой стороне. Каменные плечи поднимаются на разные высоты. С улицы 24 ступени на площадку, дверь смещена на 1,11 м. Дальше по настилу через поворот к двери в прясло. Свет верхней лестнице даёт отверстие слева из города. С земли прохода наружу нет.

Ближний уровень 7 792 треугольника, средний 1 916, дальний 664. Материалов 5/3/3, поверхностей в GLB 5/4/4. На стенде обрезан дальний конец стены. Угол и два отверстия в тени со стороны рва менее различимы, чем на 05.

## Учебная разборка первой версии

[Взрыв-схема и сечения](construction/index.html) · [место у рва](construction/context.svg) · [схема](construction/ring.svg) · [учебный остов](construction/Bauprobe.blend). Далее до раздела о воспроизведении сохранён разбор ранней версии с её размерами, ошибками и предложениями. Ссылки на игровые виды ведут к версии V.

## Что открыть

1. Сохраните рядом `index.html`, `study.js`, `viewer.js` и `atlas.css` или откройте страницу прямо из папки `construction` в браузере с WebGL. Сервер не требуется. Выберите башню, ворота или стену, перемещайте ползунок. Поворачивайте мышью, приближайте колесом. Кнопка части подсвечивает узел и показывает пояснение. «Только этот узел» скрывает остальное. Графа «Исходная проба» доступна для трёх собранных объектов. Строки ошибок ведут к соответствующим частям пробы.
2. Ниже каждого вида — горизонтальный план и два разреза поверхностей в собранном состоянии. В плане показаны следы А–А, Б–Б. Числа в метрах. Страница читает сетки с округлением до миллиметра. Измерения скриптов сделаны до округления. Для выпуска, лестницы, угла, шва и башенного входа есть свои узлы. В учебной сцене кадр 1 собирает восемь коллекций, кадр 100 разносит их по назначению. Точность подгонки деталей проверять в кадре 1. Временная опалубка и леса показаны вместе с результатом разных стадий.
3. В исходной пробе LOD0 виден по умолчанию. На кадре 1 ворота открыты, 52 створки сошлись, 69–82 выдвинут засов, к 95 он отведён, 139–150 открыто. Две петлевые оси отстоят от центра на 1,80 м, ход засова 0,41 м. Каморка справа из города. Дверь на оси петли, отдельное окно и якорь `ANCHOR_place__gate_north`. Доступ внутрь каморки и управление в движке не сделаны. Положение ключей и гербовое оформление в ранних кадрах условны F.

| [Из города](views/approach.jpg) | [Под сводом](views/vault.jpg) | [Заперто](views/lock.jpg) | [Петля](views/detail.jpg) |
|---|---|---|---|
| ![Подход](views/approach.jpg) | ![Проезд](views/vault.jpg) | ![Притвор](views/lock.jpg) | ![Палец](views/detail.jpg) |
| [Башня](views/tower.jpg) | [Каморка](views/keeper.jpg) | [С хода](views/walk.jpg) | [Улица и ров](construction/context.svg) |
| ![Башня](views/tower.jpg) | ![Каморка](views/keeper.jpg) | ![Галерея](views/walk.jpg) | ![Профиль](construction/context.svg) |

## Что известно и что принято

Основания у каждого решения собраны в [досье](evidence.md). Даты и счёт имеют местную опору B, геометрия и приёмы ниже имеют уровень C, если не помечены иначе. Числа — размеры моделей. Эскиз относится к июлю 1513 года. Наружный каменный пояс 1540–1544, заставу 1807, мансарды и барочные верхи исключаю. Снимки XX–XXI веков использованы для масштаба и чтения узлов.

| Узел | Первая проба | Учебное допущение и чем проверить |
|---|---|---|
| `turm-3` | 6,50 × 6,50 м, до карниза 12, до вершины 16,50. Стена 0,76. Ось у старой линии, западный вход не задан. | Учебный разрез сохраняет габарит и добавляет проход насквозь. Для следующего варианта проверить 5 × 4 м, H 14, сдвинуть в город, три каменные стороны и лёгкий тыл. Ориентиры Schweinehirtenturm и Säuturm. |
| Hadertor | 11,052 × 9,014 м. Карниз +14, вершина +20. Полуциркульные порталы шириной 3,10, пяты +2,85, замок +4,40. Свод проезда шириной 4,32, пята +3,64. | При испытании сохранить ось, просвет и два боковых входа. На гравюрах много щипцов. Проверить короткий конёк и один облегчённый верх над внутренним устьем. Крупный объём сравним с Villingen, для малой башни велик. |
| Стена | Два отрезка 24,775 и 5,450 м, толщина 1,60. Кладка до +4,49, балки 0,16, доски 0,07. Настил +4,72. За парапетом крыша до +8. | В остове 18 подъёмов по 0,25 до +4,50, балки 0,16 и доски 0,06. Ход остался на +4,72. Кровля 2,70 м поперёк, два ската от конька, свесы в разные стороны. Уступ и консоли сверять с Ehingen и Solothurn. |
| Вода и ров | По обе стороны колеи в проезде лотки глубиной 44 мм. Земля и вода снаружи условны. | Местный ливневый выпуск и два прохода Stadtbach раздельны. На юге вход лотка, на севере сброс в ров. У нового поворота под пятой требуется проём в основании. |
| Цвет | В раннем прогоне использована общая пробная палитра. | В остове светлая полоса означает шов, охра — тёсаный камень, зелёный — переложенное, бирюза — леса и кружала, синий — водоотвод. В узле двух захваток красным выделена граница работ. Это легенда. |

## От шнура до кровли

Для опыта взят пролёт длиной 8,40 м. На длине нынешней открытой городской линии 1292,86 м и при длительности 26–31 год средний темп составил бы 42–50 м в год без вычета проёмов. Это условная оценка для разметки смены захваток. Она ничего не говорит о фактической длине работ данного года или одновременности строительства стен, башен и ворот. Валы, замковая граница и обходы меняют длину периметра.

| Очередь и деталь | Зачем, на чём стоит и как собирают | Что проверяю у готовой части |
|---|---|---|
| 1. Оси и ров | Мастер размечает створ кольями и шнуром, обходчик сверяет углы, строители оставляют путь вдоль будущих ворот. Первым вскрывают небольшой участок и отводят воду. Грунт выбирают лопатой и киркой, вывозят корзинами и телегой. Между стеной и бровкой оставляют ненарушенную полосу. | Край котлована не подрезает подошву. Открытый фронт работ ограничен участком, который успеют закрепить. Поздняя сплошная облицовка в расчёт не входит. |
| 2. Пята на сухом склоне | На плотном дне выравнивают отдельные горизонтальные полки. На них широкие камни, выше два более узких пояса. В опыте 2,12 → 1,86 → 1,60 м, низ −1,68. На углу разнесённые подошвы поднимаются по 0,26 м. | Проверить дно на каждом уступе. Перепад гасят высотой постели и добавочным рядом, а длинные камни заводят через перелом. Горизонтальные швы не скатываются вслед рельефу. В опыте уступ схематичен, через вертикальный стык ещё нужна связь. |
| 3. Сырой участок у Wachbach | В служебной траншее за ограждением из досок на забитых кольях отчерпывают воду и выбирают ил до несущего грунта. Каменную пяту закладывают короткими окнами. Временный щит виден в узле выпуска. | Колья держат борт, как в обследовании Besenval. Опоры всей стены на сваях я не предполагаю. При размыве вскрывать участок под подпоркой. Мягкое основание без обследования остаётся риском. |
| 4. Две версты и сердцевина | Каменотёс проверяет постель молотом и теслом по камню, угловые блоки — угольником и отвесом. Растворщик готовит известковый раствор с песком, подручные подают вёдра и камень. На постель 12 мм по шнуру кладут оба лица. Камень 238 мм высотой, глубины 360 и 350 мм, отдельные тычки 510 и 490. Пространство до другого лица заполняют обломками и раствором с подбивкой пустот. | Длинная сторона повёрнута то вдоль, то в тело. Швы в соседних рядах и на двух лицах разведены. Камни связываются с ядром. Одиночные округлые камни, состав раствора и толщина каждого природного ряда не обмерены в Мергентхайме. |
| 5. Угол и два сезона | Поднимают угловые маяки впереди поля. На изломе камни проходят на 350 мм в очередное плечо через ряд. В конце сезона сводят торец уступами, закрывают от дождя. Весной снимают рыхлую корку, очищают и увлажняют старую постель, переводят новые зубья с одного лица на другое. | Две версты сходятся в плане. В отдельном опыте десять рядов, 18 мм растворного контакта двух кампаний, излом во всех трёх слоях. Сквозная вертикальная щель от земли до хода была бы слабым местом. Это схема вероятной работы, настоящий шов мог остаться прямым. |
| 6. Пальцы лесов | Плотник вводит поперечины 120 × 120 мм в оставленные гнёзда и запирает поперечным упором за второй верстой. Доски лежат на соседних пальцах. Собранные на земле части подают верёвкой, тяжёлые — воротом. Первую площадку ставят до поднятия следующей полосы стен. | На прямой стене 4 опоры с шагом 1,80 м. Гнёзда в свету 140 × 150 мм на +1,35 и +2,85. Башенный узел показан с зазором 160 мм. После разборки часть отверстий заложена заподлицо, одна пробка вынесена. Привязка к Solothurn, рис. 26, 31–32. |
| 7. Дверь, окно, щель | Простенки растут вместе с ядром. У узких световых и дозорных отверстий оставляют косяки, внутрь расширяют откос для обзора. Перемычку шире света кладут на обе постели до продолжения рядов. У боковых дверей башен в опыте заход по 180 мм. | Пятка перемычки не должна упасть в гнездо балки. В прясле просвет над досками начинается в 1,04 м. Наличие стрелковых щелей здесь C, тип оружия и интервал по городу неизвестны. |
| 8. Проезд и свод | Сначала основание щёк. На лежнях ставят подпёртые кружала, стягивают рамы и обшивают доской. Камни ведут попарно от пят. Крайний клин в вершине ставят последним, швы заполняют раствором. Пазухи наверху заполняют уравновешенно. После твердения постепенно ослабляют клинья снизу и переставляют опалубку. | Нагрузка проходит через кольцо в боковые массивы. У портала 19 клиньев, под аркой 390 мм, в своде восемь поясов по 23 клина, постель 400 мм. В опыте одни кружала у входа и один переставляемый пролёт. Связи рам, клинья опускания и расчёт распора ещё требуются. |
| 9. Перекрытия башен | До замыкания пояса поднимают балки с опорой концов на 220 мм во внутренней версте. У лаза обрезанный конец принимает вымен между двумя соседними целыми балками. Сверху настил. В turm-3 уровни +4,701 и +7,770. Боковые площадки ворот около +4,72 переходят лестницами на пол +7,12, выше второй пол +10,26. | Балки связывают противоположные стены при надёжном закреплении концов. Свободный верх лестницы должен выводить человека рядом с лазом. Во время строительства временный подъём отделён от постоянного. |
| 10. Ход и подъём | Поперечины на кладке несут выступающие внутрь концы, под ними подкосы. Доски вдоль стены оставляют зазоры 4 мм. У лестницы поперечный брус и разрыв в ограде 1,14 м. Пятки тетив на камне двора, верх притянут к кромке. | Подъём со стороны города сохраняет свободную полосу вдоль прясла. У башни стена вплотную подходит к щеке, настил входит в порог. Швы крыши у камня требуют отдельного укрытия. |
| 11. Кровля и сток | На обе стены кладут лежни, через затяжки и стойки поднимают конёк хода. На башне замыкают опорную раму, ставят затяжки, стойку и подкосы. Накосные ноги принимают короткие стропила. Обрешётка на опыте показана поясами. Черепицу укладывают к коньку от капели. | Стойки и угловой распор должны попадать в обвязку. Башенные свесы отдают воду на землю в каменный лоток. В схеме галереи два выдолбленных желоба с перепадом 60 мм за 8,40 м. Подвес, выпуск и защита дерева ещё не решены. Непрерывный желоб вдоль всего кольца не предполагаю. |
| 12. Починки к июлю | Подкосить ослабленный верх, выбирать вымытое короткими окнами. Сначала вернуть тычки и ядро, затем лицо и шов. Вынуть сгнившие концы под временной подхваткой, дать новым сухую опору. В опыте низ слева прочинен поштучно в рядах 3–8, выше справа переложено поле в рядах 10–15. | Камень замены доходит до сердцевины. У старого ряда подтекает вода у дырки, у нового резче ребро. Различие возраста читается по форме работ. Эти две починки F, документированного года у них нет. |

На башнях выше цоколя показаны укрупнённые подъёмы кладки между опорами. Ряды и раствор во всех подробностях разбираются на отдельной прямой стене. Сжатая схема башни не доказывает перевязку каждого из тысяч камней. Узлы лесов и кружал дают последовательность монтажа, не расчёт допустимой нагрузки.

## Обмер прохода и опоры

[Проверка по готовым сеткам](construction/survey.py) совмещает вертикальные лучи по трём линиям с пересечением оболочки движущегося прямоугольника. Ширина 0,62 м, от подошвы до головы 1,85, низ оболочки поднят на 25 мм. Ось человека смещена внутрь на 0,46 м. Лучи по краям и центру с шагом до 10 см должны попадать в доски. Средний уклон проверен на каждом из 48 звеньев L60, локальный по рельефу через 25 см. У двух крайних мест дополнительно построены соседние звенья исходным способом в памяти.

| Ось плана по точкам с нуля | Длина испытания, м | Поперечников | Наибольший уклон досок | Высота от досок, м | Ошибка уровня до, мм |
|---|---:|---:|---:|---:|---:|
| От восточной щеки turm-3 к Hadertor | 24,775 | 250 | 0,697 % | 2,237 | 0,01 |
| Восточное продолжение | 5,450 | 56 | 0,205 % | 2,237 | 0,01 |
| 40 → 41, от (28, 185,5) до (58, 179,5) | 112,003 | 1128 | 2,236 % | 2,237 | 0,04 |
| 34, угол 78,853° у (−188, 172,5) | 70,511 | 725 | 2,432 % | 2,237 | 0,07 |

На самом крутом звене перепад +0,619 м за 30,59 м, средний уклон +2,023 %. Максимум на коротком участке у поворота 34. На четырёх проверенных участках между торцами нет ни разрыва настила, ни пересечения с оболочкой. Из 5196 точек оси ни одна не вышла из земли за счёт выемок. На пяти срезах по двум краям, трём уровням и коллизии проверено 40 точек. Координаты в плане совпали с расчётными до 0,01 мм. Низ коллизии проверялся отдельно на отметке −1,60, видимый низ на −1,65 м. Эти 50 мм ещё нужно согласовать. **Поход через башни прерывается**. Сами доски не дают непрерывного пути по всему кольцу.

[Учебная кладка](construction/verify.py) проверена отдельно. Всего 5984 замкнутых тела в восьми разборах. В прямом прясле для каждого из 506 камней двух лиц в 18 рядах измерена проекция постели на сплошной низ. Раствор в шве 12 мм, дырки под пальцы без временного дерева. Наименьшая опора 76,19 % при контрольной границе 70 %, разбежка торцов соседних рядов от 150 мм при границе 75 мм. Это выбранные проверки модели. Для ядра из реального неровного бута и расчёта прочности модель недостаточна. Дополнительно проверены семь полных рядов поворота с заходом 350 мм и десять рядов шва между захватками с разрывом 18 мм, площадь каждого ряда и отсутствие наложений в плане.

| Горизонтальные участки остова | Сечений | Перепад у порога | Просвет вверх |
|---|---:|---:|---:|
| Обе двери и пол turm-3 | 167 | 0 мм | 1,970 м |
| Ворота, площадки запада и востока | 53 + 53 | 0,86 и 4,14 мм | 1,970 м |
| Переход ворот выше свода | 116 | 0 мм | 2,800 м |
| Прямое прясло у прохода лестницы | 141 | 0 мм | 2,200 м |

Для воза на открытых воротах, в том числе по коллизии, протянуты два сплошных габарита вдоль уклона дороги. Первый 2,06 × 2,67 м, второй 3,098 × 2,80 м с контрольным отступом по 1 мм от косяков. Низ на 2 мм выше гребня. Прямой проезд свободен на трёх уровнях детализации. Для первого остаётся по 0,52 м на борт. Манёвр с поворотом передка и переход на мост здесь не проверялись.

## Свои ошибки

Числа относятся к первой пробе, пока не оговорено обратное. [Обмер](construction/audit.py) делит LOD0 по связным островам. Получились 542 части башни, 1140 неподвижных частей ворот, 304 у створок, 21 у двери привратника, 512 у стены. [Открыть на модели](construction/index.html) можно 16 измерений. Кнопки переключают на разобранную исходную пробу.

| № | Что обнаружено | Предложение |
|---|---|---|
| 1 | Подошва башни до −1,68 м той же ширины 760 мм, что и стенка выше. Распределения на более широкую пяту нет. | Уступы с расширением на надёжной постели, отдельно у входа и в сырой земле. |
| 2 | На 108 угловых камнях башни и 128 у ворот глубина лишь 48 мм. На первом шве 14 мм пустоты. | Укладывать через угол длинной стороной поочерёдно, дать связь с ядром и заполнить швы. |
| 3 | Внутри turm-3 от нуля до низа верха 11,76 м, балок перекрытия 0. | Замкнуть уровни опорными поясами и оставить лаз, показать опору обрезанных концов. |
| 4 | За дверью turm-3 с востока 4,701 м до условной земли. С запада отсутствует выход. | Площадка по всей глубине башни и согласованный порог с обеих сторон. |
| 5 | При входе в Hadertor с боевого хода падение 4,719 и 4,724 м. Между сводом и верхом пусто на 7,73 м. | Раздельные боковые площадки и переход выше свода с подъёмом с каждой стороны. |
| 6 | Кровли — цельные объёмы высотой 4,74 и 6,24 м. В них нет открытой опорной рамы. | Проверить постановку затяжек, стоек и стропил до покрытия. |
| 7 | 18 концов под карнизом малой башни не доходят 20 мм до плоскости стены. | Показать сквозную балку, ложащуюся на обвязку, и её настоящий торец. |
| 8 | Клинья передней арки, все 19, входят в стену на 0 мм. Зазор между первым клином и опорой 14,17 мм. | Развести несущий пояс и отделку. Учебная пята шириной 390 мм, оставить раствор на опоре. |
| 9 | При пролёте цилиндрического свода 4,32 м ширина постели на щеке 0 мм. В вершине над внутренней дугой всего 230 мм до плоскости верха. | Посадить на уступ, замкнуть кольца по кружалам. В опыте опора 400 мм. Распор и заполнение пазух проверить особо. |
| 10 | Простенок отнимает 255 мм у проёма привратника 970 мм. За косяком останется 715 мм, стоят две тёмные заглушки. | Перенести косяки вместе с петлёй, прорезать возврат до каморки, оставить видимую глубину. |
| 11 | В проезде лоток падает к городу на 53,79 мм, там земля выше дна на 38,89 мм. | Дать продолжение в уличный сток до устройства мощения. Отдельно проверить карман у колесоотбойника. |
| 12 | 18 ремонтных вставок стены имеют толщину лишь 34,54–54,40 мм. | Вскрыть кладку до годного камня и перевязать с сердцевиной. Показать две разновременные починки. |
| 13 | У 96 досок хода поперечный перепад 0 мм. Нет проверенного пути для косого дождя у щеки. | Дать свободную кромку стока у стойки и зазоры, отвести воду с полки от заделки балки. |
| 14 | На первой стойке ограждение пересекает её на всю толщину поручня 120 мм без выборки. | Прервать на стойке или сместить и вырезать посадку. Проверить плечо соединения. |
| 15 | Сплошная коллизия стены до +7,00 занимает ещё 2,28 м над полом. Объём башни целиком закрыт. | При допуске наверх нужен отдельный пол, перила, проёмы и разрывы возле лестниц, затем проверка в движке. |
| 16 | Площадь turm-3 в 2,11 раза больше Schweinehirtenturm, Hadertor в 4,15 раза больше Jakobstor. Малая башня выступает наружу примерно на половину глубины. | [Сопоставить высоты и планы](construction/index.html#scale). Проверить уменьшение и сдвиг башни внутрь по H06. Проезд и привязку ворот до решения сохранить. Это риск масштаба, точного обмера утраченных башен нет. |

### Что ещё не сходится в учебной разборке

Эти наблюдения печатаются отдельно от проверок, которые обязаны пройти. Они служат заданием на следующую версию.

| № | Слабое место | Как проверить изменение |
|---|---|---|
| 17 | В воротах на приставном подъёме у ступени +5,019 м до препятствия всего 1,761 м. Шесть лучей из 78 ниже 1,85 м. | Сдвинуть край лаза и вымен в сторону пролёта, начать с 150 мм. Повторить все 26 ступеней и провести объём тела через выход. На turm-3 75 лучей с 25 ступеней препятствий до 2,41 м не нашли. |
| 18 | У лестницы к стене 20 проступей, подъём 225 мм, шаг 143 мм, крутизна 57,47°. Шестьдесят лучей дали высоту от 1,98 м. | Для повседневного подъёма развернуть марш вдоль стены и удлинить. Поручень, вынос и место у подножия проверить с возом. |
| 19 | В башнях по 32 длинных угловых камня из 224 и 264. Выше +1,68 м остались крупные пояса без зуба. | Проверить выборочно по одному развёрнутому углу у двери, карниза и гнезда. Показать реальное сцепление верст в этих местах. |
| 20 | Длиннейшие затяжки 6,04 и 8,554 м. Пространственная жёсткость и прогиб схемой не проверены. | Проследить от каждого подкоса нагрузку до стены, проверить сечение и опору стыка. Поддержку над порталом не ставить посреди свода. |
| 21 | Два жёлоба имеют падение по 60 мм на 8,40 м. Конец без носика сбрасывает воду на дерево. | Привязать конец к свободному выпуску между стойками. Внизу нужна каменная отмостка с уклоном от стены. |
| 22 | В местном выпуске при уклоне 2 % дно кончается в грунте на 777 мм ниже поверхности. | На [северном сечении](construction/context.svg) при продолжении уклона откос пересекается на 8,79 м от оси. От конца на 1,07 м нужно ещё 7,72 м лотка под бермой, с местом для чистки. |
| 23 | У прохода Stadtbach верх досок на 121 мм ниже расчётной земли в северных воротах и на 12 мм выше в южных. | Свести с фактическим верхом дороги и съёмной плитой, проверить кромку выреза земли до 10 мм и отсутствие второй поверхности. |
| 24 | Первое устье попало под въезд на мост. Высоты 70 мм при необходимом просвете 260 мм. | Улицы уже развернули закрытую часть вбок. Учебная развёртка исправлена, ранняя проба оставлена для сравнения. |
| 25 | При обходе съезда лоток попадает под западный устой внешней арки. Перекрытие с пятой поперёк на внутренней грани 612 мм, на наружной 945 мм. | Отдельный проход воды под разгрузочной аркой с пятами за кромками обеих щёк. Решётка съёмная у оси стены, где её можно вынуть. Проверить вместе с запором, съездом и основанием. |

## Берма, дворы и вода

[Сечение у (32,5, −233,75)](construction/context.svg) читается от оси стены. Положительные расстояния направлены в город. По L50 ближний дом занимает +15,12…+22,388 м. От внутреннего лица до него 14,32 м без выступов и оград. Сохраняю для проверки C подъём до +4,60 м, далее 0,40 м зазора и полосу для проезда +5,00…+8,60 м. Остаток годится под двор, поленницу под навесом, плетень и небольшую гряду F. Под лестницей и у старого известкового шва редкая вытоптанная трава, у капели щебень, в колее голая земля. За плотными дворами оставить доступ к ремонту. Конкретный дом у башни сверять с [картой](construction/ring.svg), осью его двери и вылетом крыши. В ряде мест полного проезда нет, обход придётся искать по улице до следующего разрыва. Не назначать всем домовладельцам право встроиться в стену.

Снаружи от оси до ближней бровки рва 8,1 м, дальняя в 19,9 м, дно на 2,959 м ниже местного нуля. Это профиль макета C. Предполагаю земляной откос, тропу наверху, выкошенную середину и местную кладку у выхода воды. Сквозная облицовка и одинаковая полная ширина 70 Fuß в 1513 не подтверждены. До кромок Wachbach и Wachbach-Ost по плану от ближайшей точки наружной грани 44,23 и 23,69 м. Сырой низ возможен по рельефу и близости русла. Ни отметку грунтовых вод, ни заполнение всего рва это не даёт.

Различаю три системы стока.

1. Вода с крыши и колеи идёт по локальным лоткам в уличный сток. Разрывы в пробе указаны выше. Отдельный образец арочного водостока через стену имеет ложе шириной 700 мм и семь прутьев с зазором 72 мм. Свободно 78 % ширины до учёта рамы и сора. Это проверка сечения и уклона, расход не считался.
2. [Два рыночных рукава](../../docs/handoffs/tasks/steinbau.md#стык-со-strassen-и-muehlen-рабочие-координаты-c) проходят через укрепления общим руслом на юге и общим на севере. В двух учебных узлах свет 600 мм, щёки по 180 мм, под досками 260 мм. По 16 досок толщиной 100 мм опираются прямо на выборку. Две снимаются, железо можно вынуть вверх. На участках по 1,60 м в обе стороны от оси южных ворот дно падает на 75,88 и 68,65 мм. В северных до поворота всего 2,40 мм, после него 94,59 мм. До поворота малейший порог или занос меняет картину. В пространстве нужно учитывать поворот, в учебном узле ось развёрнута на прямой. Дату двух ручьёв и доводы о направлении см. в [досье](evidence.md).
3. Внешний лоток перед Oberes Tor приходит к (−10,6, 197), дно +2,349 м. У Hadertor прежняя точка (47, −238) лежала в 0,861 м от подхода Steg_04 (47,23, −238,83). [Обмер моста, № 18](../bruecken/inspection.md#настил-у-hadertor) даёт низ рампы −1,520 и дефицит 190 мм. [Согласованный путь](../strassen/water.py) поворачивает у (45, −231,5) и проходит в полосе 1,20 м между (44,056, −239,573) и (46,171, −243,534). [Расчёт](construction/context.py) даёт на наружной плоскости ворот дно −1,870 м у оси лотка. Отменённый выход показан пунктиром. От новой точки с дном −2,083 до (47,9, −245,2), урез −4,08 м, перепад 1,997 м. Строитель мельниц ведёт внешний жёлоб, задача садов ведёт струю 0,80 м на запад к X −96,6. В конце закрытой части дно на 1,967 м выше поверхности рва, здесь требуется опора. Все координаты C.

## Как менять прясла в серии

Проектная длина около 1,5 км. Длина открытой городской L60 на момент проверки 1292,864 м. Отдельно учитываются ограда замка, разрывы у башен и поперечные связи. Не растягивать план для получения круглого числа.

- Строить от принятого порога к следующему с общей системой высот. На каждом стыке задавать ось среза, торцевые точки кладки, порог, верх настила и свес. На повороте делить по биссектрисе, при пересечении свесов выделять отдельный узел. Первую и последнюю стойки привязывать к дверям, остальные к концам несущих балок.
- Менять высоту подошвы ступенями по твёрдой постели, парапет согласовывать с настилом. На южном подъёме чаще менять уровень кладки. В низинах отделять переживший подмыв тёмный низ от сухой надстройки и новой отмостки. Следы сырости давать по пути воды от щели и жёлоба.
- Работы датировать интервалом от времени незадолго до 1335 до 1361. К лету 1513 прошло около 152–183 лет. Захватку завершать у угла, башни, изменения породы или высоты подмостей. Границу следующей менять в плане и по высоте. Ремонт, разборку гнезда, смену камня и утолщение версты связывать с одним событием. У старой выбоины новый низ и прежний верх могут соседствовать. Возраст и швы внутри такого поля согласованы.
- Имя и форма привязаны к [таблице 19 + 4](../../docs/handoffs/tasks/steinbau.md#девятнадцать-башен-и-четверо-ворот). Менять тип тыла, высоту дозора, вход, размещение лестницы и вид кровли по назначению. Самостоятельный обход у доминиканцев, открытый тыл у Ochsengasse и ворота с караулкой дают разные задачи. Удержание башни конкретной семьёй по позднему имени не устанавливается.
- Повторяемые мелочи выбирать по постоянному идентификатору участка, захватке, номеру ряда и месту камня. Не повторять через заданное число пролётов починку, проём или мокрое пятно. В углу перевязка важнее случайного размера. Одинаковое гнездо должно совпасть на обоих лицах. На дальних уровнях оставить изломы карнизов, глубину проёмов, крупный шов и выход настила.

## Цена исходной пробы

Числа из [check.py](check.py). В каждой клетке треугольники / разные материалы. Подвижные части увеличивают число поверхностей. Пределы сосредоточены в `LIMITS`, отдельно от производственных скриптов. Цена учебного остова в бюджет не входит.

| Объект | LOD0 | LOD1 | LOD2 |
|---|---:|---:|---:|
| Hadertor с механизмом | 23 518 / 10 | 8 582 / 7 | 862 / 4 |
| turm-3 | 7 154 / 7 | 3 682 / 5 | 166 / 4 |
| Предел на башню либо ворота | 60 000 / 12 | 12 000 / 8 | 1 200 / 4 |
| Стена, вместе 30,225 м | 6 480 / 6 | 1 728 / 3 | 240 / 2 |
| На метр / материалов на секцию | 214,39 / 6 | 57,17 / 3 | 7,94 / 2 |
| Предел на метр / на секцию | 500 / 6 | 100 / 4 | 12 / 2 |

У ворот 17 / 14 / 7 поверхностей. В обменных GLB для всего участка вместе с коллизией 35 / 22 / 13 примитивов. На каждом проверены нормаль, касательная, метровая развёртка и цвет износа с четырьмя компонентами. N-гоны разбиваются во временной копии. В GLB получились отдельные дорожки анимации, 3 / 3 / 2 клипа. Вдали засов опущен из модели. Нужна синхронизация створок и засова по одному времени в обёртке Godot. Проверка 150 кадров на каждом уровне в Blender не доказывает её в игре. Вручную просмотрены 37 кадров прохода, 12 кругового обзора и 30 движения створок на раннем свете.

## Воспроизвести

Запуск из корня с Blender 5.3.1, проектным окружением Python и Godot 4.8 stable в GODOT_BIN. Скрипт пишет в новый каталог внешнего кеша. Удалять каждый пробный каталог после осмотра, чтобы не накапливать импорты.

```bash
art/stadtbefestigung/run.sh build
art/stadtbefestigung/run.sh check
art/stadtbefestigung/run.sh cart
art/stadtbefestigung/run.sh views
```

- `build` выдаёт новый исходник и список во временный каталог. Проверки читают сохранённый в проекте ассет.
- `check` проверяет оси, клинья, полы, ход, 150 кадров на каждом уровне, GLB и стыки, затем пропускает строки через сборщик и проверяет фахверк в игровом GLB каморки. Вывод verify.py про 26 ступеней относится к учебной разборке. У версии III внутри ворот 22 ступени. Для проверки берётся временный экспорт Stadtmodell.blend. Из полученной папки city файл gate_north.glb передан как Hadertor.glb.
- После обновления игры сборщиком `cart` ставит шесть строк и HadertorSteg в чистую копию прогулки, запускает tests/city.gd и проверяет сечение 2,40 × 2,35 м в 321 положении от улицы до выезда за мост. Высота опоры взята по девяти лучам в полосе 12 см, низ габарита на 4 см выше неё. Модель не рассчитывает базу колёс, повозку и упряжь.
- `views` снимает отдельный стенд с подвижными створками, `physics` выполняет его физическую проверку без кадров. Оба режима проверяют и габарит воза с временным грунтом. Поворот и размеры подчинены [договору](../../docs/dev/structure.md). Геометрия авторская для проекта, используемые карты и условия — в [общей библиотеке](../materials/README.md). Исторические снимки и цели генератора в модель не входят.
