extends SceneTree

## Только техническая упаковка готовых вырезок image_gen. Растения и альфа берутся из PNG.
const CELL := 256
const MARGIN := 10
const CUT := 115


func padding(sheet: Image, region: Rect2i) -> Image:
    var sprite := sheet.get_region(region)
    sprite.resize(CELL-2*MARGIN,CELL-2*MARGIN,Image.INTERPOLATE_BILINEAR)
    var padded := Image.create_empty(CELL,CELL,false,Image.FORMAT_RGBA8)
    padded.blit_rect(sprite,Rect2i(Vector2i.ZERO,sprite.get_size()),Vector2i(MARGIN,MARGIN))
    var bytes := padded.get_data()
    var mask := PackedByteArray()
    var queue := PackedInt32Array()
    mask.resize(CELL*CELL)
    for i in mask.size():
        if bytes[4*i+3]>=CUT:
            mask[i] = 1
            queue.append(i)
    print("Cell ",region.position," coverage ",snappedf(float(queue.size())/mask.size(),.001))
    # Продлить пигмент своего растения до полей. Альфа исходной вырезки сохраняется.
    var index := 0
    while index<queue.size():
        var i := queue[index]
        index += 1
        for offset in [-1,1,-CELL,CELL]:
            var j: int = i+offset
            if j<0 or j>=mask.size() or mask[j] or absi(j%CELL-i%CELL)>1:
                continue
            mask[j] = 1
            queue.append(j)
            for k in 3:
                bytes[4*j+k] = bytes[4*i+k]
    assert(queue.size()==CELL*CELL)
    return Image.create_from_data(CELL,CELL,false,Image.FORMAT_RGBA8,bytes)


func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var source := Image.load_from_file(args[0])
    if not source or source.get_size()!=Vector2i(1254,1254) or FileAccess.file_exists(args[1]):
        push_error("Нужен оригинал из паспорта и свободное место назначения")
        quit(1)
        return
    source.convert(Image.FORMAT_RGBA8)
    var atlas := Image.create_empty(4*CELL,4*CELL,false,Image.FORMAT_RGBA8)
    var edges := [0,314,628,941,1254]
    for j in 4:
        for i in 4:
            var region := Rect2i(edges[i],edges[j],edges[i+1]-edges[i],edges[j+1]-edges[j])
            var tile := padding(source,region)
            atlas.blit_rect(tile,Rect2i(0,0,CELL,CELL),Vector2i(i,j)*CELL)
    var result := atlas.save_png(args[1])
    print("Atlas ",result)
    quit(result)
