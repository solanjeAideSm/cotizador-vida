/*
  Lógica del frontend del cotizador (sin frameworks).
  - Si la página se abre desde el puerto 5500 (servidor local de desarrollo),
    usa el API en 127.0.0.1:8000.
  - En cualquier otro caso (por ejemplo, Render) usa la misma origen ("").
*/

(function () {
  "use strict";

  const API_BASE = (window.location.port === "5500") ? "http://127.0.0.1:8000" : "";

  // Utilidad: formatear moneda en es-MX
  function formatearMoneda(valor) {
    if (typeof valor !== "number" || !isFinite(valor)) {
      return "—";
    }
    return new Intl.NumberFormat("es-MX", {
      style: "currency",
      currency: "MXN",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(valor);
  }

  function formatearFecha(iso) {
    try {
      const d = new Date(iso);
      return new Intl.DateTimeFormat("es-MX", {
        dateStyle: "medium",
        timeStyle: "short",
      }).format(d);
    } catch (e) {
      return iso || "—";
    }
  }

  // --- Página: index.html (cotizador) ---
  function initCotizador() {
    const form = document.getElementById("formulario-cotizacion");
    if (!form) return;

    const btnCotizar = document.getElementById("btn-cotizar");
    const btnGuardar = document.getElementById("btn-guardar");
    const mensajeApi = document.getElementById("mensaje-api");

    const estadoVacio = document.getElementById("estado-vacio");
    const resultadoContenido = document.getElementById("resultado-contenido");

    // Campos
    const inputEdad = document.getElementById("edad");
    const selectSexo = document.getElementById("sexo");
    const selectFumador = document.getElementById("fumador");
    const inputPlazo = document.getElementById("plazo");
    const inputSA = document.getElementById("sumaAsegurada");

    // Último resultado para guardar
    let ultimoPayloadEntrada = null;

    function limpiarErroresCampo() {
      ["error-edad", "error-sexo", "error-fumador", "error-plazo", "error-sumaAsegurada"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) el.textContent = "";
      });
    }

    function mostrarErrorCampo(id, mensaje) {
      const el = document.getElementById(id);
      if (el) el.textContent = mensaje;
    }

    function validarFormularioLocal() {
      limpiarErroresCampo();
      let valido = true;

      const edad = Number(inputEdad.value);
      const sexo = selectSexo.value;
      const fumador = selectFumador.value;
      const plazo = Number(inputPlazo.value);
      const sa = Number(inputSA.value);

      if (!inputEdad.value || !Number.isInteger(edad) || edad < 18 || edad > 70) {
        mostrarErrorCampo("error-edad", "La edad debe estar entre 18 y 70 años.");
        valido = false;
      }
      if (!sexo) {
        mostrarErrorCampo("error-sexo", "Selecciona el sexo.");
        valido = false;
      }
      if (!fumador) {
        mostrarErrorCampo("error-fumador", "Selecciona si fuma o no.");
        valido = false;
      }
      if (!inputPlazo.value || !Number.isInteger(plazo) || plazo < 1 || plazo > 30) {
        mostrarErrorCampo("error-plazo", "El plazo debe estar entre 1 y 30 años.");
        valido = false;
      }
      if (!inputSA.value || !isFinite(sa) || sa < 100000 || sa > 10000000) {
        mostrarErrorCampo("error-sumaAsegurada", "La suma asegurada debe estar entre 100,000 y 10,000,000 MXN.");
        valido = false;
      }

      // Validación de plazo + edad ajustada (regla del servidor)
      if (valido) {
        let edadBase = sexo === "Mujer" ? (edad - 3) : edad;
        if (fumador === "Si") edadBase += 2;
        if ((edadBase + plazo) > 100) {
          mostrarErrorCampo("error-plazo", "El plazo excede la edad máxima de la tabla (plazo + edad ajustada ≤ 100).");
          valido = false;
        }
      }

      return valido;
    }

    function mostrarResultado(res) {
      document.getElementById("r-edad-ajustada").textContent = String(res.edad_ajustada);
      document.getElementById("r-prima-tarifa-anual").textContent = formatearMoneda(res.prima_tarifa_anual);
      document.getElementById("r-prima-mensual").textContent = formatearMoneda(res.prima_mensual);
      document.getElementById("r-prima-neta").textContent = formatearMoneda(res.prima_neta);
      document.getElementById("r-prima-muerte-accidental").textContent = formatearMoneda(res.prima_muerte_accidental);
      document.getElementById("r-prima-invalidez").textContent = formatearMoneda(res.prima_invalidez);
      document.getElementById("r-prima-riesgo").textContent = formatearMoneda(res.prima_riesgo);

      if (estadoVacio) estadoVacio.classList.add("oculto");
      if (resultadoContenido) resultadoContenido.classList.remove("oculto");
    }

    function ocultarResultado() {
      if (estadoVacio) estadoVacio.classList.remove("oculto");
      if (resultadoContenido) resultadoContenido.classList.add("oculto");
    }

    form.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      mensajeApi.textContent = "";
      mensajeApi.className = "mensaje-api";

      if (!validarFormularioLocal()) {
        ultimoPayloadEntrada = null;
        btnGuardar.disabled = true;
        ocultarResultado();
        return;
      }

      const payload = {
        edad: Number(inputEdad.value),
        sexo: selectSexo.value,
        fumador: selectFumador.value,
        plazo: Number(inputPlazo.value),
        sumaAsegurada: Number(inputSA.value),
      };

      btnCotizar.disabled = true;
      btnCotizar.textContent = "Cotizando...";

      try {
        const resp = await fetch(API_BASE + "/cotizar", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });

        if (!resp.ok) {
          let detalle = "Ocurrió un error al calcular la cotización.";
          try {
            const dataErr = await resp.json();
            if (dataErr && dataErr.detail) detalle = String(dataErr.detail);
          } catch (e) {
            // ignorar
          }
          mensajeApi.textContent = detalle;
          mensajeApi.className = "mensaje-api error";
          ultimoPayloadEntrada = null;
          btnGuardar.disabled = true;
          ocultarResultado();
          return;
        }

        const data = await resp.json();
        if (data && data.resultado) {
          mostrarResultado(data.resultado);
          ultimoPayloadEntrada = payload;
          btnGuardar.disabled = false;
          mensajeApi.textContent = "Cotización calculada correctamente.";
          mensajeApi.className = "mensaje-api exito";
        } else {
          mensajeApi.textContent = "Respuesta inesperada del servidor.";
          mensajeApi.className = "mensaje-api error";
        }
      } catch (err) {
        mensajeApi.textContent = "No se pudo conectar con el servidor. Verifica que el API esté en ejecución.";
        mensajeApi.className = "mensaje-api error";
        ultimoPayloadEntrada = null;
        btnGuardar.disabled = true;
        ocultarResultado();
      } finally {
        btnCotizar.disabled = false;
        btnCotizar.textContent = "Cotizar";
      }
    });

    btnGuardar.addEventListener("click", async function () {
      mensajeApi.textContent = "";
      mensajeApi.className = "mensaje-api";

      if (!ultimoPayloadEntrada) {
        mensajeApi.textContent = "Primero realiza una cotización válida.";
        mensajeApi.className = "mensaje-api error";
        return;
      }

      btnGuardar.disabled = true;
      btnGuardar.textContent = "Guardando...";

      try {
        const resp = await fetch(API_BASE + "/cotizaciones", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(ultimoPayloadEntrada),
        });

        if (!resp.ok) {
          let detalle = "No se pudo guardar la cotización.";
          try {
            const dataErr = await resp.json();
            if (dataErr && dataErr.detail) detalle = String(dataErr.detail);
          } catch (e) {
            // ignorar
          }
          mensajeApi.textContent = detalle;
          mensajeApi.className = "mensaje-api error";
          btnGuardar.disabled = false;
          btnGuardar.textContent = "Guardar cotización";
          return;
        }

        await resp.json();
        mensajeApi.textContent = "Cotización guardada correctamente. Puedes verla en Historial.";
        mensajeApi.className = "mensaje-api exito";
        btnGuardar.textContent = "Guardada";
      } catch (err) {
        mensajeApi.textContent = "No se pudo conectar con el servidor. Verifica que el API esté en ejecución.";
        mensajeApi.className = "mensaje-api error";
        btnGuardar.disabled = false;
        btnGuardar.textContent = "Guardar cotización";
      }
    });
  }

  // --- Página: historial.html ---
  function initHistorial() {
    const cuerpo = document.getElementById("cuerpo-historial");
    if (!cuerpo) return;

    const mensaje = document.getElementById("mensaje-historial");
    const btnRefrescar = document.getElementById("btn-refrescar");
    const estadoVacio = document.getElementById("estado-historial-vacio");

    async function cargarHistorial() {
      mensaje.textContent = "";
      mensaje.className = "mensaje-api";
      cuerpo.innerHTML = "";

      try {
        const resp = await fetch(API_BASE + "/cotizaciones");
        if (!resp.ok) {
          mensaje.textContent = "No se pudo obtener el historial.";
          mensaje.className = "mensaje-api error";
          if (estadoVacio) estadoVacio.classList.remove("oculto");
          return;
        }
        const datos = await resp.json();
        if (!Array.isArray(datos) || datos.length === 0) {
          if (estadoVacio) estadoVacio.classList.remove("oculto");
          return;
        }
        if (estadoVacio) estadoVacio.classList.add("oculto");

        for (const item of datos) {
          const tr = document.createElement("tr");
          tr.innerHTML = `
            <td>${item.id}</td>
            <td>${formatearFecha(item.fecha)}</td>
            <td>${item.edad}</td>
            <td>${item.sexo}</td>
            <td>${item.fumador}</td>
            <td>${item.plazo}</td>
            <td>${formatearMoneda(item.sumaAsegurada)}</td>
            <td>${item.edad_ajustada}</td>
            <td>${formatearMoneda(item.prima_tarifa_anual)}</td>
            <td>${formatearMoneda(item.prima_mensual)}</td>
            <td><button class="btn-borrar" data-id="${item.id}" type="button">Borrar</button></td>
          `;
          cuerpo.appendChild(tr);
        }

        // Delegación para borrar
        cuerpo.querySelectorAll(".btn-borrar").forEach((btn) => {
          btn.addEventListener("click", async function () {
            const id = btn.getAttribute("data-id");
            if (!id) return;
            const confirmar = window.confirm("¿Deseas borrar esta cotización (ID " + id + ")?");
            if (!confirmar) return;

            btn.disabled = true;
            btn.textContent = "Borrando...";
            try {
              const respDel = await fetch(API_BASE + "/cotizaciones/" + id, { method: "DELETE" });
              if (respDel.status === 204) {
                mensaje.textContent = "Cotización eliminada.";
                mensaje.className = "mensaje-api exito";
                cargarHistorial();
              } else if (respDel.status === 404) {
                mensaje.textContent = "La cotización no existe.";
                mensaje.className = "mensaje-api error";
                cargarHistorial();
              } else {
                mensaje.textContent = "No se pudo borrar la cotización.";
                mensaje.className = "mensaje-api error";
                btn.disabled = false;
                btn.textContent = "Borrar";
              }
            } catch (err) {
              mensaje.textContent = "No se pudo conectar con el servidor.";
              mensaje.className = "mensaje-api error";
              btn.disabled = false;
              btn.textContent = "Borrar";
            }
          });
        });
      } catch (err) {
        mensaje.textContent = "No se pudo conectar con el servidor. Verifica que el API esté en ejecución.";
        mensaje.className = "mensaje-api error";
        if (estadoVacio) estadoVacio.classList.remove("oculto");
      }
    }

    if (btnRefrescar) {
      btnRefrescar.addEventListener("click", cargarHistorial);
    }

    cargarHistorial();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initCotizador();
    initHistorial();
  });
})();