extends SubViewport

## Contact sheets are labelled inside Godot. No exposure adjustments after rendering.
const STEP := 6


func prepare(captions: Array, rows: Array, cell: Vector2i) -> void:
    disable_3d = true
    render_target_update_mode = UPDATE_ALWAYS
    size = Vector2i(164 + captions.size()*(cell.x+STEP), 60 + rows.size()*(cell.y+STEP))
    var bg := ColorRect.new()
    bg.color = Color("1d2225")
    bg.size = size
    add_child(bg)
    for i in captions.size():
        label(captions[i], Rect2i(158+i*(cell.x+STEP), 0, cell.x, 60), 26)
    for i in rows.size():
        label(rows[i], Rect2i(0, 60+i*(cell.y+STEP), 158, cell.y), 21)


func label(caption: String, rect: Rect2i, font_size: int) -> void:
    var item := Label.new()
    item.add_theme_font_size_override("font_size",font_size)
    item.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    item.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    item.text = caption
    item.position = rect.position
    item.size = rect.size
    add_child(item)


func put(image: Image, row: int, column: int, cell: Vector2i) -> void:
    image.resize(cell.x, cell.y, Image.INTERPOLATE_LANCZOS)
    var tile := TextureRect.new()
    tile.texture = ImageTexture.create_from_image(image)
    tile.position = Vector2i(158+column*(cell.x+STEP),60+row*(cell.y+STEP))
    add_child(tile)


func save(path: String) -> void:
    for i in 3:
        await RenderingServer.frame_post_draw
    if get_texture().get_image().save_jpg(path,.87) != OK:
        push_error(path)
    queue_free()
