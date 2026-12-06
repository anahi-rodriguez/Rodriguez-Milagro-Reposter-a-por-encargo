const SESION_CLIENTE = "dulceEncargoClienteToken";
const dialogoCuenta = document.querySelector("#dialogo-cuenta");
const dialogoCarritoAuth = document.querySelector("#dialogo-carrito");
const dialogoPedido = document.querySelector("#dialogo-confirmar-pedido");
const dialogoMisPedidos = document.querySelector("#dialogo-mis-pedidos");
const vistasCuenta = {
  login: document.querySelector("#vista-login-cuenta"),
  registro: document.querySelector("#vista-registro-cuenta"),
  perfil: document.querySelector("#vista-perfil-cuenta"),
};
const formularioLogin = document.querySelector("#form-login-cliente");
const formularioRegistro = document.querySelector("#form-registro-cliente");
const formularioPerfil = document.querySelector("#form-perfil-cliente");
const formularioPedido = document.querySelector("#form-confirmar-pedido");
const fechaEntregaPedido = document.querySelector("#fecha-entrega-pedido");
const resumenConfirmacion = document.querySelector("#resumen-confirmacion");
const numeroHNLAuth = new Intl.NumberFormat("es-HN", { style: "currency", currency: "HNL" });
let tokenCliente = null;
let clienteActual = null;

function mensajeDeCuenta(id, texto, tipo = "") {
  const elemento = document.querySelector(id);
  elemento.textContent = texto;
  elemento.classList.toggle("error", tipo === "error");
  elemento.classList.toggle("exito", tipo === "exito");
}

function abrirVistaCuenta(vista) {
  if (vista !== "registro") {
    formularioRegistro.elements.password.value = "";
    formularioRegistro.elements.confirmar_password.value = "";
  }
  for (const [nombre, elemento] of Object.entries(vistasCuenta)) {
    elemento.hidden = nombre !== vista;
  }
  for (const selector of ["#mensaje-login", "#mensaje-registro", "#mensaje-perfil"]) {
    mensajeDeCuenta(selector, "");
  }
  if (!dialogoCuenta.open) dialogoCuenta.showModal();
}

function cambiarAccionesCuenta(cliente) {
  const autenticado = Boolean(cliente);
  document.querySelector("#acciones-visitante").hidden = autenticado;
  document.querySelector("#acciones-cliente").hidden = !autenticado;
  document.querySelector("#nombre-cliente").textContent = cliente ? cliente.username : "";
}

function fechaLocalMasDias(dias) {
  const fecha = new Date();
  fecha.setDate(fecha.getDate() + Math.max(1, dias));
  const año = fecha.getFullYear();
  const mes = String(fecha.getMonth() + 1).padStart(2, "0");
  const dia = String(fecha.getDate()).padStart(2, "0");
  return `${año}-${mes}-${dia}`;
}

function mostrarLineasConfirmacion(resumen) {
  resumenConfirmacion.replaceChildren();
  for (const item of resumen.items) {
    const fila = document.createElement("p");
    fila.textContent = `${item.nombre} × ${item.quantity} — ${numeroHNLAuth.format(item.precio * item.quantity)}`;
    resumenConfirmacion.append(fila);
  }
  document.querySelector("#estimado-total").textContent = numeroHNLAuth.format(resumen.total);
  document.querySelector("#estimado-anticipo").textContent = numeroHNLAuth.format(resumen.total * 0.5);
}

async function iniciarCompra() {
  if (!esClienteCompleto(clienteActual) || !tokenCliente) {
    dialogoCarritoAuth.close();
    abrirVistaCuenta("login");
    mensajeDeCuenta("#mensaje-login", "Inicia sesión como cliente para confirmar tu pedido.", "info");
    return;
  }
  const resumen = window.DulceEncargoTienda.obtenerResumenCarrito();
  if (!resumen) {
    window.DulceEncargoTienda.mostrarAviso("El carrito está vacío o no se pudo validar.", "error");
    return;
  }

  document.querySelector("#mensaje-pedido").textContent = "";
  document.querySelector("#ver-pedidos-tras-confirmar").hidden = true;
  mostrarLineasConfirmacion(resumen);
  fechaEntregaPedido.min = fechaLocalMasDias(resumen.diasPreparacion || 2);
  fechaEntregaPedido.value = fechaEntregaPedido.min;
  formularioPedido.elements.anticipo.value = (resumen.total * 0.5).toFixed(2);
  formularioPedido.elements.direccion.value = "";
  dialogoCarritoAuth.close();
  try {
    const respuesta = await fetch("/clientes/me", {
      headers: { Authorization: "Bearer " + tokenCliente },
    });
    if (respuesta.status === 401) {
      cerrarSesionCliente();
      abrirVistaCuenta("login");
      mensajeDeCuenta("#mensaje-login", "Tu sesión terminó. Inicia sesión para continuar.", "error");
      return;
    }
    if (!respuesta.ok) throw new Error("No se pudo cargar la dirección del perfil.");
    const perfil = await respuesta.json();
    formularioPedido.elements.direccion.value = perfil.direccion || "";
    dialogoPedido.showModal();
  } catch {
    document.querySelector("#mensaje-pedido").textContent =
      "No se pudo preparar la confirmación. El carrito se conservó; intenta nuevamente.";
    dialogoPedido.showModal();
  }
}

function mensajeErrorPedido(status) {
  if (status === 400) return "No se pudo aceptar el pedido. Revisa el anticipo, la fecha y la disponibilidad de los productos.";
  if (status === 422) return "Revisa los datos del pedido e intenta nuevamente.";
  return "No se pudo crear el pedido. El carrito se conservó; intenta nuevamente más tarde.";
}

async function confirmarPedido(evento) {
  evento.preventDefault();
  if (!tokenCliente || !esClienteCompleto(clienteActual)) {
    document.querySelector("#mensaje-pedido").textContent = "Inicia sesión como cliente para continuar.";
    return;
  }
  const resumen = window.DulceEncargoTienda.obtenerResumenCarrito();
  if (!resumen) {
    document.querySelector("#mensaje-pedido").textContent = "El carrito ya no está disponible. No se creó el pedido.";
    return;
  }
  const boton = document.querySelector("#enviar-pedido");
  boton.disabled = true;
  document.querySelector("#mensaje-pedido").textContent = "Enviando pedido...";
  const cuerpo = {
    fecha_entrega: formularioPedido.elements.fecha_entrega.value,
    direccion: formularioPedido.elements.direccion.value.trim(),
    anticipo: Number(formularioPedido.elements.anticipo.value),
    detalles: resumen.items.map(({ product_id, quantity }) => ({
      producto_id: product_id,
      cantidad: quantity,
    })),
  };
  try {
    const respuesta = await fetch("/clientes/me/pedidos/", {
      method: "POST",
      headers: {
        Authorization: "Bearer " + tokenCliente,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(cuerpo),
    });
    if (respuesta.status === 401) {
      cerrarSesionCliente();
      dialogoPedido.close();
      abrirVistaCuenta("login");
      mensajeDeCuenta("#mensaje-login", "Tu sesión terminó. Inicia sesión para continuar.", "error");
      return;
    }
    if (!respuesta.ok) throw new Error(mensajeErrorPedido(respuesta.status));
    const carritoLimpiado = window.DulceEncargoTienda.vaciarCarritoTrasPedidoCreado();
    formularioPedido.reset();
    let pedidoId = "";
    try {
      const pedido = await respuesta.json();
      if (Number.isSafeInteger(pedido.id) && pedido.id > 0) pedidoId = ` #${pedido.id}`;
    } catch {
      // El HTTP 201 confirma que se creó; no repetir el envío si falla la lectura de la respuesta.
    }
    document.querySelector("#mensaje-pedido").textContent =
      `Pedido${pedidoId} creado y pendiente de revisión.` +
      (carritoLimpiado ? "" : " El navegador no pudo borrar la copia guardada del carrito.");
    document.querySelector("#ver-pedidos-tras-confirmar").hidden = false;
  } catch (error) {
    document.querySelector("#mensaje-pedido").textContent = error.message || mensajeErrorPedido(500);
  } finally {
    boton.disabled = false;
  }
}


function agregarPedidoAlHistorial(pedido, indice) {
  const articulo = document.createElement("article");
  articulo.className = "pedido-historial";

  const titulo = document.createElement("h3");
  titulo.textContent = `Mi pedido ${indice + 1}`;

  const estadoPedido = document.createElement("p");
  estadoPedido.textContent = `Estado: ${pedido.estado}`;

  const fechas = document.createElement("p");
  fechas.textContent = `Pedido: ${pedido.fecha_pedido} · Entrega: ${pedido.fecha_entrega}`;

  const direccion = document.createElement("p");
  direccion.textContent = `Entrega en: ${pedido.direccion}`;

  const importe = document.createElement("p");
  importe.textContent = `Total ${numeroHNLAuth.format(pedido.total)} · Anticipo ${numeroHNLAuth.format(pedido.anticipo)}`;

  const lista = document.createElement("ul");

  for (const detalle of pedido.detalles || []) {
    const linea = document.createElement("li");
    linea.textContent = `${detalle.producto} × ${detalle.cantidad}`;
    lista.append(linea);
  }

  articulo.append(titulo, estadoPedido, fechas, direccion, importe, lista);

  document.querySelector("#lista-mis-pedidos").append(articulo);
}



async function abrirMisPedidos() {
  if (!esClienteCompleto(clienteActual) || !tokenCliente) return;

  const estado = document.querySelector("#estado-mis-pedidos");
  const lista = document.querySelector("#lista-mis-pedidos");

  lista.replaceChildren();
  estado.textContent = "Cargando tus pedidos...";
  dialogoMisPedidos.showModal();

  try {
    const respuesta = await fetch("/clientes/me/pedidos/", {
      headers: { Authorization: "Bearer " + tokenCliente },
    });

    if (respuesta.status === 401) {
      cerrarSesionCliente();
      dialogoMisPedidos.close();
      abrirVistaCuenta("login");
      mensajeDeCuenta("#mensaje-login", "Tu sesión terminó. Inicia sesión para consultar tus pedidos.", "error");
      return;
    }

    if (!respuesta.ok) {
      throw new Error("No se pudieron cargar tus pedidos. Intenta nuevamente.");
    }

    const pedidos = await respuesta.json();

    if (!pedidos.length) {
      estado.textContent = "Todavía no tienes pedidos.";
      return;
    }

    estado.textContent = `Has realizado ${pedidos.length} ${pedidos.length === 1 ? "pedido" : "pedidos"}. Este es tu historial de compras.`;

    pedidos.forEach((pedido, indice) => {
      agregarPedidoAlHistorial(pedido, indice);
    });

  } catch (error) {
    estado.textContent = error.message || "No se pudieron cargar tus pedidos.";
  }
}


function guardarTokenSesion(token) {
  try {
    sessionStorage.setItem(SESION_CLIENTE, token);
    return true;
  } catch {
    return false;
  }
}

function leerTokenSesion() {
  try {
    return sessionStorage.getItem(SESION_CLIENTE);
  } catch {
    return null;
  }
}

function borrarTokenSesion() {
  try {
    sessionStorage.removeItem(SESION_CLIENTE);
  } catch {
    // El token tambien se elimina de la memoria de esta pagina.
  }
}

async function consultarUsuarioActual(token) {
  const respuesta = await fetch("/auth/me", {
    headers: { Authorization: "Bearer " + token },
  });
  if (!respuesta.ok) throw new Error("No se pudo validar la sesion.");
  return respuesta.json();
}

function esClienteCompleto(usuario) {
  return Boolean(
    usuario &&
    usuario.rol === "cliente" &&
    Number.isSafeInteger(usuario.id) &&
    usuario.id > 0 &&
    Number.isSafeInteger(usuario.cliente_id) &&
    usuario.cliente_id > 0
  );
}

function mensajeErrorRegistro(status) {
  if (status === 409) return "No se pudo completar el registro con esos datos. Revisa el usuario y el correo.";
  if (status === 422) return "Revisa los campos e intenta nuevamente.";
  if (status === 400) return "Las contrasenas deben coincidir y tener al menos 8 caracteres.";
  return "No se pudo completar el registro. Intenta nuevamente mas tarde.";
}

function mensajeErrorPerfil(status) {
  if (status === 409) return "No se pudo guardar. Verifica que el correo no este en uso.";
  if (status === 422) return "Revisa los campos e intenta nuevamente.";
  return "No se pudo guardar el perfil. Intenta nuevamente mas tarde.";
}

async function iniciarSesion(evento) {
  evento.preventDefault();
  const username = formularioLogin.elements.username.value.trim();
  const password = formularioLogin.elements.password.value;
  const cuerpo = new URLSearchParams({ username, password });
  mensajeDeCuenta("#mensaje-login", "Validando acceso...");

  try {
    const respuesta = await fetch("/auth/login", { method: "POST", body: cuerpo });
    if (respuesta.status === 401) {
      throw new Error("Usuario o contrasena incorrectos.");
    }
    if (!respuesta.ok) throw new Error("No se pudo iniciar sesion. Intenta nuevamente.");
    const datosToken = await respuesta.json();
    const usuario = await consultarUsuarioActual(datosToken.access_token);

    if (!esClienteCompleto(usuario)) {
      throw new Error("Esta cuenta no es de cliente. El acceso del personal se realiza desde el sistema interno.");
    }

    tokenCliente = datosToken.access_token;
    clienteActual = usuario;
    const guardado = guardarTokenSesion(tokenCliente);
    const carritoCargado = window.DulceEncargoTienda.transferirCarritoInvitadoAUsuario(usuario.id);
    cambiarAccionesCuenta(usuario);
    dialogoCuenta.close();
    formularioLogin.reset();

    if (!guardado) {
      window.DulceEncargoTienda.mostrarAviso(
        "Sesion iniciada. El navegador no permite conservarla al recargar la pagina.",
        "info"
      );
    } else if (!carritoCargado) {
      window.DulceEncargoTienda.mostrarAviso(
        "Sesion iniciada. El carrito no se pudo validar o guardar y seguira temporalmente en esta pagina.",
        "error"
      );
    } else {
      window.DulceEncargoTienda.mostrarAviso("Sesion iniciada. Tu carrito esta asociado a esta cuenta.", "exito");
    }
  } catch (error) {
    tokenCliente = null;
    clienteActual = null;
    borrarTokenSesion();
    formularioLogin.elements.password.value = "";
    mensajeDeCuenta("#mensaje-login", error.message, "error");
  }
}

async function registrarCliente(evento) {
  evento.preventDefault();
  const datos = Object.fromEntries(new FormData(formularioRegistro).entries());
  mensajeDeCuenta("#mensaje-registro", "Creando cuenta...");

  try {
    const respuesta = await fetch("/auth/registro", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(datos),
    });
    if (!respuesta.ok) throw new Error(mensajeErrorRegistro(respuesta.status));
    const usuario = await respuesta.json();
    if (usuario.rol !== "cliente" || !usuario.cliente_id) {
      throw new Error("No se pudo confirmar el registro de cliente.");
    }

    const nombreUsuario = datos.username;
    formularioRegistro.reset();
    formularioLogin.reset();
    formularioLogin.elements.username.value = nombreUsuario;
    abrirVistaCuenta("login");
    mensajeDeCuenta(
      "#mensaje-login",
      "Cuenta creada. Inicia sesion para continuar con tu carrito.",
      "exito"
    );
  } catch (error) {
    formularioRegistro.elements.password.value = "";
    formularioRegistro.elements.confirmar_password.value = "";
    mensajeDeCuenta("#mensaje-registro", error.message, "error");
  }
}

async function abrirPerfil() {
  abrirVistaCuenta("perfil");
  mensajeDeCuenta("#mensaje-perfil", "Cargando perfil...");
  try {
    const respuesta = await fetch("/clientes/me", {
      headers: { Authorization: "Bearer " + tokenCliente },
    });
    if (respuesta.status === 401) {
      cerrarSesionCliente();
      dialogoCuenta.close();
      return;
    }
    if (!respuesta.ok) throw new Error("No se pudo cargar el perfil.");
    const perfil = await respuesta.json();
    formularioPerfil.elements.nombre.value = perfil.nombre || "";
    formularioPerfil.elements.telefono.value = perfil.telefono || "";
    formularioPerfil.elements.correo.value = perfil.correo || "";
    formularioPerfil.elements.direccion.value = perfil.direccion || "";
    mensajeDeCuenta("#mensaje-perfil", "");
  } catch (error) {
    mensajeDeCuenta("#mensaje-perfil", error.message, "error");
    if (!tokenCliente) dialogoCuenta.close();
  }
}

async function guardarPerfil(evento) {
  evento.preventDefault();
  const datos = Object.fromEntries(new FormData(formularioPerfil).entries());
  mensajeDeCuenta("#mensaje-perfil", "Guardando cambios...");
  try {
    const respuesta = await fetch("/clientes/me", {
      method: "PUT",
      headers: {
        Authorization: "Bearer " + tokenCliente,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(datos),
    });
    if (respuesta.status === 401) {
      cerrarSesionCliente();
      dialogoCuenta.close();
      return;
    }
    if (!respuesta.ok) throw new Error(mensajeErrorPerfil(respuesta.status));
    const actualizado = await respuesta.json();
    formularioPerfil.elements.nombre.value = actualizado.nombre || "";
    formularioPerfil.elements.telefono.value = actualizado.telefono || "";
    formularioPerfil.elements.correo.value = actualizado.correo || "";
    formularioPerfil.elements.direccion.value = actualizado.direccion || "";
    mensajeDeCuenta("#mensaje-perfil", "Perfil actualizado.", "exito");
  } catch (error) {
    mensajeDeCuenta("#mensaje-perfil", error.message, "error");
  }
}

function cerrarSesionCliente() {
  borrarTokenSesion();
  tokenCliente = null;
  clienteActual = null;
  cambiarAccionesCuenta(null);
  formularioLogin.reset();
  formularioRegistro.reset();
  formularioPerfil.reset();
  if (dialogoPedido.open) dialogoPedido.close();
  if (dialogoMisPedidos.open) dialogoMisPedidos.close();
  window.DulceEncargoTienda.cargarCarritoInvitado();
  window.DulceEncargoTienda.mostrarAviso(
    "Sesion cerrada. El carrito de esta cuenta se conserva para cuando vuelvas a iniciar sesion.",
    "info"
  );
}

async function iniciarTiendaConSesion() {
  const catalogoListo = await window.DulceEncargoTienda.catalogoListo;
  if (catalogoListo) window.DulceEncargoTienda.cargarCarritoInvitado();
  const tokenGuardado = leerTokenSesion();

  if (tokenGuardado) {
    try {
      const usuario = await consultarUsuarioActual(tokenGuardado);
      if (!esClienteCompleto(usuario)) throw new Error("La cuenta no es de cliente.");
      tokenCliente = tokenGuardado;
      clienteActual = usuario;
      cambiarAccionesCuenta(usuario);
      if (catalogoListo) {
        window.DulceEncargoTienda.transferirCarritoInvitadoAUsuario(usuario.id);
      } else {
        window.DulceEncargoTienda.mostrarAviso(
          "La sesion sigue activa; el carrito se mostrara cuando vuelva el catalogo.",
          "error"
        );
      }
      return;
    } catch {
      borrarTokenSesion();
      tokenCliente = null;
      clienteActual = null;
    }
  }

  cambiarAccionesCuenta(null);
  if (catalogoListo) {
    window.DulceEncargoTienda.cargarCarritoInvitado();
  }
}

document.querySelector("#abrir-login").addEventListener("click", () => abrirVistaCuenta("login"));
document.querySelector("#abrir-registro").addEventListener("click", () => abrirVistaCuenta("registro"));
document.querySelector("#ir-registro").addEventListener("click", () => abrirVistaCuenta("registro"));
document.querySelector("#ir-login").addEventListener("click", () => abrirVistaCuenta("login"));
document.querySelector("#abrir-perfil").addEventListener("click", abrirPerfil);
document.querySelector("#cerrar-sesion-cliente").addEventListener("click", cerrarSesionCliente);
document.querySelector("#cerrar-cuenta").addEventListener("click", () => dialogoCuenta.close());
dialogoCuenta.addEventListener("close", () => {
  formularioLogin.elements.password.value = "";
  formularioRegistro.elements.password.value = "";
  formularioRegistro.elements.confirmar_password.value = "";
});
formularioLogin.addEventListener("submit", iniciarSesion);
formularioRegistro.addEventListener("submit", registrarCliente);
formularioPerfil.addEventListener("submit", guardarPerfil);
formularioPedido.addEventListener("submit", confirmarPedido);
document.querySelector("#abrir-mis-pedidos").addEventListener("click", abrirMisPedidos);
document.querySelector("#cerrar-confirmar-pedido").addEventListener("click", () => dialogoPedido.close());
document.querySelector("#cerrar-mis-pedidos").addEventListener("click", () => dialogoMisPedidos.close());
document.querySelector("#ver-pedidos-tras-confirmar").addEventListener("click", () => {
  dialogoPedido.close();
  abrirMisPedidos();
});
window.DulceEncargoCuenta = { iniciarCompra, abrirMisPedidos };
iniciarTiendaConSesion();
