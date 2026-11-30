// ---------- Sección de Recetas: qué ingredientes lleva cada producto ----------
let editandoRecetaId = null;

async function cargarRecetas() {
  try {
    const [productos, ingredientes] = await Promise.all([llamarApi("/productos/"), llamarApi("/ingredientes/")]);
    catalogoIngredientes = ingredientes;
    const selector = $("receta-producto");
    const anterior = selector.value;
    selector.innerHTML = "";
    for (const p of productos) {
      const opcion = el("option", p.nombre);
      opcion.value = p.id;
      selector.appendChild(opcion);
    }
    if (anterior) selector.value = anterior;
    await dibujarReceta();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

async function dibujarReceta() {
  const cuerpo = $("filas-receta");
  cuerpo.innerHTML = "";
  const idProducto = $("receta-producto").value;
  if (!idProducto) {
    const fila = el("tr");
    const celda = el("td", "Primero crea un producto", "vacio");
    celda.colSpan = 4;
    fila.appendChild(celda);
    cuerpo.appendChild(fila);
    $("receta-resumen").textContent = "";
    return;
  }
  try {
    const lineas = await llamarApi("/receta/producto/" + idProducto);
    $("receta-resumen").textContent =
      lineas.length + " ingrediente(s) por cada unidad. Al confirmar un pedido se descuentan del inventario.";
    if (lineas.length === 0) {
      const fila = el("tr");
      const celda = el("td", "Este producto todavía no tiene receta", "vacio");
      celda.colSpan = 4;
      fila.appendChild(celda);
      cuerpo.appendChild(fila);
      return;
    }
    for (const linea of lineas) {
      const fila = el("tr");
      fila.appendChild(el("td", "#" + linea.id, "col-id"));
      fila.appendChild(el("td", linea.ingrediente));
      fila.appendChild(el("td", linea.cantidad + " " + linea.unidad, "dinero"));
      const acciones = el("td", "", "solo-admin");
      acciones.appendChild(crearBoton("Editar", "secundario", () => abrirFormularioReceta(linea)));
      acciones.appendChild(crearBoton("Quitar", "peligro", () => quitarDeReceta(linea)));
      fila.appendChild(acciones);
      cuerpo.appendChild(fila);
    }
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

function abrirFormularioReceta(linea = null) {
  editandoRecetaId = linea ? linea.id : null;
  $("titulo-receta").textContent = linea ? "Editar cantidad" : "Agregar ingrediente a la receta";
  $("error-receta").textContent = "";
  const selector = $("receta-ingrediente");
  selector.innerHTML = "";
  for (const ing of catalogoIngredientes) {
    const opcion = el("option", ing.nombre + " (" + ing.unidad + ")");
    opcion.value = ing.id;
    selector.appendChild(opcion);
  }
  if (linea) selector.value = linea.ingrediente_id;
  selector.disabled = Boolean(linea); // al editar solo se cambia la cantidad
  $("receta-cantidad").value = linea ? linea.cantidad : "";
  $("dialogo-receta").showModal();
}

async function quitarDeReceta(linea) {
  const seguro = await confirmar({
    titulo: "¿Quitar " + linea.ingrediente + " de la receta?",
    mensaje: "El ingrediente seguirá existiendo en el inventario.",
    textoSi: "Sí, quitar",
    peligro: true,
    icono: "eliminar",
  });
  if (!seguro) return;
  try {
    await llamarApi("/receta/" + linea.id, { method: "DELETE" });
    mostrarMensaje("Ingrediente quitado de la receta");
    dibujarReceta();
  } catch (error) {
    mostrarMensaje(error.message, "error");
  }
}

$("receta-producto").addEventListener("change", dibujarReceta);
$("btn-nueva-receta").addEventListener("click", () => abrirFormularioReceta());
$("btn-cancelar-receta").addEventListener("click", () => $("dialogo-receta").close());

$("form-receta").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const datos = {
    producto_id: Number($("receta-producto").value),
    ingrediente_id: Number($("receta-ingrediente").value),
    cantidad: Number($("receta-cantidad").value),
  };
  const editando = editandoRecetaId !== null;
  try {
    await llamarApi(editando ? "/receta/" + editandoRecetaId : "/receta/", {
      method: editando ? "PUT" : "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    $("dialogo-receta").close();
    mostrarMensaje(editando ? "Cantidad actualizada" : "Ingrediente agregado a la receta");
    dibujarReceta();
  } catch (error) {
    $("error-receta").textContent = error.message; // por ejemplo: ese ingrediente ya está en la receta
  }
});