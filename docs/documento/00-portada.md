---
title: "Compilador de MiniLang"
subtitle: "Documento técnico del Proyecto Final"
lang: es-MX
documentclass: article
geometry: margin=2.3cm
fontsize: 11pt
mainfont: DejaVu Serif
sansfont: DejaVu Sans
monofont: DejaVu Sans Mono
monofontoptions: "Scale=0.82"
linkcolor: blue
urlcolor: blue
toc: false
numbersections: true
header-includes:
  - \usepackage{fvextra}
  - \DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,commandchars=\\\{\}}
  - \RecustomVerbatimEnvironment{verbatim}{Verbatim}{breaklines,breakanywhere}
  - \usepackage{titling}
  - \renewcommand{\maketitle}{}
---

```{=latex}
\begin{titlepage}
\centering
{\large INSTITUTO POLITÉCNICO NACIONAL\par}
{\large ESCUELA SUPERIOR DE CÓMPUTO\par}
\vspace{2.2cm}
{\Large Unidad de aprendizaje: Compiladores\par}
\vspace{1.2cm}
{\Huge\bfseries Compilador de MiniLang\par}
\vspace{0.4cm}
{\Large Documento técnico del Proyecto Final\par}
\vspace{2cm}
{\large\textbf{Integrantes}\par}
\vspace{0.3cm}
{\large Flores Islas Chrystian Fernando\par Gutiérrez Luna Miguel Ángel\par López Ávila Jorge\par}
\vspace{1.5cm}
{\large Grupo: 5CV4 \quad Semestre 2027-1\par}
\vspace{0.3cm}
{\large Profesor: Enrique Alfonso Carmona García\par}
\vfill
{\large Versión 1.0 \quad 30 de noviembre de 2026\par}
\end{titlepage}
\tableofcontents
\newpage
```
