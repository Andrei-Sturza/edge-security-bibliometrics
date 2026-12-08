# Figures and cross-check in bibliometrix (R) for the Assignment 4 paper
# ---------------------------------------------------------------------------
# Runs the original bibliometrix functions on the exported corpus, with the
# settings of the paper, and saves every figure as a 300-dpi PNG and a PDF at
# IEEE column width (3.5 in) or text width (7.16 in). The tables of the paper
# come from scripts/05_analyse.py, which re-implements the same definitions;
# the CSV files written here are used to compare the two.
#
# Requirements: R >= 4.3, install.packages(c("bibliometrix", "yaml", "ggplot2",
#               "htmlwidgets", "webshot2")) and Chrome or Chromium for webshot2
# Input:        data/processed/corpus_bibliometrix_scopus.csv  (make corpus)
#               data/processed/corpus_ids.csv                  (committed)
# Usage:        Rscript r/bibliometrix_analysis.R      (from the repository root)
# Output:       evidence/assignment4/bibliometrix/
#
# The CSV can also be explored in biblioshiny: library(bibliometrix); biblioshiny()
# -> Data -> Import or Load -> Import raw file(s) -> Scopus, CSV.

suppressPackageStartupMessages({
  library(bibliometrix)
  library(ggplot2)
  library(yaml)
})
stopifnot(packageVersion("bibliometrix") >= "5.0")

# self-contained HTML needs pandoc; the one shipped with quarto-cli (site) is enough
if (!nzchar(Sys.which("pandoc")) && !nzchar(Sys.getenv("RSTUDIO_PANDOC"))) {
  p <- Sys.glob(".venv/lib/python3*/site-packages/quarto_cli/bin/tools/*/pandoc")
  if (length(p)) Sys.setenv(RSTUDIO_PANDOC = dirname(normalizePath(p[1])))
}

out <- file.path("evidence", "assignment4", "bibliometrix")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
COL1 <- 3.5   # IEEE single column, inches
COL2 <- 7.16  # IEEE text width, inches
path <- function(name, ext) file.path(out, paste0(name, ".", ext))
save_csv <- function(x, name) write.csv(x, path(name, "csv"), row.names = FALSE)

# --- saving ---------------------------------------------------------------
# bibliometrix draws for a large screen; at 3.5 in its titles and labels would
# be cut. Only text sizes, margins and legend position are changed, and the
# title, caption and logo are dropped (the paper has its own captions).
ieee <- function(g, base = 7, label = NULL, axis = TRUE, points = NULL) {
  g$layers <- Filter(function(l) !inherits(l$geom, "GeomCustomAnn"), g$layers)
  if (!is.null(label)) {
    g$layers <- lapply(g$layers, function(l) {
      if (inherits(l$geom, c("GeomText", "GeomLabel", "GeomTextRepel", "GeomLabelRepel"))) {
        l$aes_params$size <- label / .pt
        if (inherits(l$geom, "GeomLabelRepel")) { # compact boxes that do not hide the bubbles
          l$geom_params$label.padding <- grid::unit(0.8, "mm")
          l$geom_params$box.padding <- grid::unit(1.5, "mm")
          l$geom_params$min.segment.length <- grid::unit(0, "mm")
          l$geom_params$seed <- 1234
          l$aes_params$fill <- scales::alpha("white", 0.75)
        }
      }
      l
    })
  }
  if (!is.null(points)) {
    g$layers <- lapply(g$layers, function(l) {
      if (inherits(l$geom, "GeomPoint") && !is.null(l$aes_params$size) && is.numeric(l$aes_params$size)) l$aes_params$size <- points
      l
    })
  }
  blank <- if (axis) NULL else theme(axis.text.x = element_blank(), axis.text.y = element_blank(), axis.ticks = element_blank())
  g + labs(title = NULL, subtitle = NULL, caption = NULL) +
    theme(text = element_text(size = base), axis.title = element_text(size = base),
          axis.text = element_text(size = base - 0.5), axis.text.x = element_text(size = base - 0.5),
          axis.text.y = element_text(size = base - 0.5), legend.text = element_text(size = base - 1),
          legend.title = element_text(size = base - 0.5), legend.key.size = grid::unit(3, "mm"),
          legend.location = "plot", plot.margin = margin(2, 4, 2, 2)) + blank
}
save_device <- function(draw, name, w, h) {
  cairo_pdf(path(name, "pdf"), width = w, height = h)
  draw()
  invisible(dev.off())
  png(path(name, "png"), width = w, height = h, units = "in", res = 300, type = "cairo")
  draw()
  invisible(dev.off())
}
save_gg <- function(g, name, w, h) save_device(function() suppressWarnings(print(g)), name, w, h)
# networkPlot() draws on the open device; the call is repeated for each device
# (clustering and layout are seeded, so both files are identical)
# (dotted names: networkPlot()'s own n would otherwise match "name")
save_net <- function(.name, .w, .h, ...) {
  net <- NULL
  save_device(function() {
    par(mar = c(0.2, 2, 0.8, 2), xpd = NA)
    net <<- networkPlot(..., Title = "", verbose = TRUE)
  }, .name, .w, .h)
  save_csv(net$cluster_res, paste0(.name, "_clusters"))
  invisible(net)
}
igraph::igraph_options(vertex.label.family = "sans")
# the Sankey plots are htmlwidgets: kept as HTML and photographed with Chrome. webshot2
# prints PDFs on a letter page, so the PDF is made with chromote, which it is built on.
# Only the spacing, the font size and the opacity of the ribbons are changed.
save_widget <- function(p, name, w, h, font = 9, pad = 8, alpha = 0.35, margin = list(l = 10, r = 10, t = 28, b = 10)) {
  p <- plotly::plotly_build(p)
  p$x$data[[1]]$node$pad <- pad
  p$x$data[[1]]$node$line <- list(width = 0) # themes without a retained link are transparent
  n <- length(p$x$data[[1]]$link$source)
  col <- p$x$data[[1]]$link$color
  if (is.null(col)) col <- rep("#A0A0A0", n)
  hidden <- grepl("^rgba\\(0,0,0,0", col)
  rgb <- grDevices::col2rgb(ifelse(hidden, "#000000", substr(col, 1, 7)))
  p$x$data[[1]]$link$color <- ifelse(hidden, "rgba(0,0,0,0)", sprintf("rgba(%d,%d,%d,%.2f)", rgb[1, ], rgb[2, ], rgb[3, ], alpha))
  p <- plotly::config(plotly::layout(p, font = list(size = font), margin = margin), displayModeBar = FALSE)
  p$x$layout$annotations <- lapply(p$x$layout$annotations, function(a) { a$font$size <- font + 2; a })
  html <- file.path(normalizePath(out), paste0(name, ".html"))
  htmlwidgets::saveWidget(p, html, selfcontained = TRUE)
  unlink(sub("\\.html$", "_files", html), recursive = TRUE)
  px <- round(c(w, h) * 96)
  webshot2::webshot(paste0("file://", html), path(name, "png"), vwidth = px[1], vheight = px[2],
                    zoom = 300 / 96, delay = 2, quiet = TRUE)
  b <- chromote::ChromoteSession$new(width = px[1], height = px[2])
  on.exit(b$close())
  loaded <- b$Page$loadEventFired(wait_ = FALSE)
  b$Page$navigate(paste0("file://", html), wait_ = FALSE)
  b$wait_for(loaded)
  Sys.sleep(2)
  doc <- b$Page$printToPDF(paperWidth = w, paperHeight = h, marginTop = 0, marginBottom = 0, marginLeft = 0,
                           marginRight = 0, printBackground = TRUE, pageRanges = "1")
  writeBin(jsonlite::base64_dec(doc$data), path(name, "pdf"))
}

# --- data -----------------------------------------------------------------
M <- convert2df("data/processed/corpus_bibliometrix_scopus.csv", dbsource = "scopus", format = "csv")
cat("documents in the export:", nrow(M), "\n")

# the corpus of the paper: the committed identifiers and citation counts, so that
# a later download does not mix papers or citations that the tables do not have
ids <- read.csv("data/processed/corpus_ids.csv")
M <- M[M$UT %in% toupper(ids$paperId), ]
M$TC <- ids$citations_s2[match(M$UT, toupper(ids$paperId))]
M$PY <- as.numeric(M$PY)
stopifnot(nrow(M) == nrow(ids))
cat("documents of the paper:", nrow(M), "\n")

# fields that the importer reads from the export but bibliometrix needs otherwise:
# the "Source" column names the databases, which would switch off the Scopus rules
M$DB <- "SCOPUS"
M$JI <- M$J9 <- M$SO # no abbreviated titles in the export; used in the document labels
M <- metaTagExtraction(M, Field = "SR")
row.names(M) <- M$SR
# cited works are cut at the first ")", so only the year may stay in parentheses
M$CR <- vapply(strsplit(M$CR, ";"), function(r) {
  r <- trimws(r)
  year <- regmatches(r, regexpr("\\([0-9]{4}\\)$", r), invert = NA)
  paste(vapply(year, function(p) paste0(gsub("[()]", " ", p[1]), if (length(p) > 1) p[2] else ""), ""),
        collapse = ";")
}, "")
M$CR[M$CR == "NA"] <- NA

# countries: affiliations are "institution, country"; the first one stands for the
# corresponding author, which the Scopus layout of the export does not carry.
# bibliometrix recodes Taiwan as China; the paper counts them separately.
co1 <- sub(".*, ", "", trimws(sub(";.*", "", M$C1)))
M$RP <- ifelse(is.na(M$C1) | M$C1 == "", NA, paste("ADDRESS,", co1))
M <- metaTagExtraction(M, Field = "AU_CO", sep = ";")
M <- metaTagExtraction(M, Field = "AU1_CO", sep = ";")
tw <- grepl(", TAIWAN(;|$)", M$C1)
cn <- grepl(", CHINA(;|$)", M$C1)
M$AU_CO[tw] <- vapply(which(tw), function(i) {
  co <- unique(trimws(strsplit(M$AU_CO[i], ";")[[1]]))
  paste(c(if (cn[i]) co else setdiff(co, "CHINA"), "TAIWAN"), collapse = ";")
}, "")
M$AU_CO <- vapply(strsplit(M$AU_CO, ";"), function(x) {
  x <- unique(trimws(x)); x <- x[!is.na(x) & x != ""]
  if (length(x)) paste(x, collapse = ";") else NA_character_
}, "")
M$AU1_CO[which(co1 == "TAIWAN")] <- "TAIWAN"

# authors: short names merge different people ("WANG Y"), so, as in the paper, the
# OpenAlex author identifier decides who is who; a repeated short name gets a number.
# The export leaves out missing identifiers, so a shorter list cannot be aligned by
# position: there, an author keeps the identifier that the same full name has in another
# paper if it is also listed in this one, and is otherwise identified by the full name.
MA <- M
field <- function(x) lapply(strsplit(x, ";"), trimws)
au <- field(M$AU); af <- field(M$AF); id <- field(M$Author.s..ID)
n_au <- lengths(au); same <- n_au == lengths(af)
full <- same & n_au == lengths(id)
known <- unique(data.frame(af = unlist(af[full]), id = unlist(id[full])))
key <- lapply(seq_along(au), function(i) {
  if (full[i]) return(id[[i]])
  if (!same[i]) return(paste("NAME", au[[i]]))
  vapply(af[[i]], function(a) {
    hit <- intersect(known$id[known$af == a], id[[i]])
    if (length(hit) == 1) hit else paste("NAME", a)
  }, "", USE.NAMES = FALSE)
})
who <- data.frame(name = unlist(au), id = unlist(key))
main <- aggregate(name ~ id, who, function(x) names(sort(table(x), decreasing = TRUE))[1])
main$n <- as.numeric(table(who$id)[main$id])
main <- main[order(main$name, -main$n, main$id), ]
k <- ave(main$n, main$name, FUN = seq_along)
main$label <- ifelse(k == 1, main$name, paste(main$name, k))
MA$AU <- vapply(key, function(i) paste(unique(main$label[match(i, main$id)]), collapse = ";"), "")
cat("authors:", nrow(main), "; papers with an incomplete list of identifiers:", sum(!full), "\n")

# keyword cleaning: same synonyms / terms to remove as config/keyword_cleaning.yaml. It
# is applied to the field itself because threeFieldsPlot() has no such options, and
# because two merged variants in one paper must count once, as in the paper.
kc <- read_yaml("config/keyword_cleaning.yaml")
syn <- unlist(lapply(names(kc$synonyms), function(k) {
  v <- toupper(unlist(kc$synonyms[[k]])); setNames(rep(toupper(k), length(v)), v)
}))
remove_terms <- toupper(unlist(kc$remove))
MK <- M
MK$DE <- vapply(strsplit(M$DE, ";"), function(x) {
  x <- trimws(x); x <- x[!is.na(x) & x != ""]
  x <- ifelse(x %in% names(syn), syn[x], x)
  x <- setdiff(unique(x), remove_terms)
  if (length(x)) paste(x, collapse = ";") else NA_character_
}, "")

# --- performance analysis -------------------------------------------------
pdf(NULL) # plot.bibliometrix() prints its graphs; they are saved below
res <- biblioAnalysis(MA, sep = ";")
s <- summary(res, k = 20, pause = FALSE, verbose = FALSE)
gr <- plot(res, k = 15, pause = FALSE)
invisible(dev.off())
tc <- sort(M$TC, decreasing = TRUE)
main_info <- rbind(s$MainInformationDF,
                   data.frame(Description = c("h-index of the collection", "Total citations"),
                              Results = c(sum(tc >= seq_along(tc)), sum(tc))))
save_csv(main_info, "main_information")
save_csv(s$MostRelSources, "most_relevant_sources")
save_csv(s$MostProdCountries, "most_productive_countries")
save_csv(res$CountryCollaboration, "countries_scp_mcp")

annual <- as.data.frame(table(M$PY)); names(annual) <- c("PY", "n")
annual$PY <- as.numeric(as.character(annual$PY))
lc <- lifeCycle(annual, forecast_years = 6, plot = FALSE)
save_csv(annual, "annual_production")
save_csv(cbind(lc$parameters_real_years, lc$metrics,
               share_of_K_2024 = sum(annual$n) / lc$parameters[["K"]]), "life_cycle")
curve <- subset(lc$complete_curve, year <= 2030)
# bibliometrix' annual production graph with the curve fitted by lifeCycle()
g <- suppressMessages(ieee(gr$AnnualScientProd) +
  geom_line(data = subset(curve, year <= 2024), aes(x = year, y = annual), colour = "#D6604D", linewidth = 0.6) +
  geom_line(data = subset(curve, year >= 2024), aes(x = year, y = annual), colour = "#D6604D", linewidth = 0.6,
            linetype = "dashed") +
  geom_point(size = 1) +
  scale_x_continuous(breaks = seq(2015, 2030, 3)))
save_gg(g, "annual_production", COL1, 2.2)
save_gg(ieee(gr$MostProdCountries) + theme(legend.position = "inside", legend.position.inside = c(0.8, 0.25)),
        "countries_scp_mcp", COL1, 2.8)

save_widget(threeFieldsPlot(MK, fields = c("SO", "DE", "AU_CO"), n = c(10, 12, 10)), "three_field", COL2, 4.2, pad = 12)

br <- bradford(M)
save_csv(br$table, "bradford"); save_csv(br$zoneSummary, "bradford_zones")
gb <- ieee(br$graph, label = 5.5, points = 0.4)
gb$layers <- lapply(gb$layers, function(l) { # zone names beside the curve instead of on it
  if (inherits(l$geom, "GeomText")) l$data$y <- c(900, 150, 150)
  l
})
save_gg(gb, "bradford", COL1, 2.4)
lt <- lotka(MA)
save_csv(lt$AuthorProd, "lotka"); save_csv(as.data.frame(lt$stat), "lotka_fit")
save_gg(ieee(lt$g, points = 1.2), "lotka", COL1, 2.2)

ap <- authorProdOverTime(MA, k = 10, graph = FALSE)
save_csv(ap$dfAU, "authors_over_time")
save_gg(ieee(ap$graph) + scale_size(range = c(1, 4)) + theme(legend.position = "bottom", legend.box = "vertical",
                                                              legend.spacing = grid::unit(0, "mm")),
        "authors_over_time", COL1, 3.2)

# --- documents ------------------------------------------------------------
lcs <- localCitations(M, fast.search = FALSE, sep = ";")
save_csv(lcs$Papers, "local_cited_documents")
rp <- rpys(M, sep = ";", timespan = c(1990, 2024), graph = FALSE)
save_csv(rp$rpysTable, "rpys")
save_gg(ieee(rp$spectroscopy, label = 6, points = 1.2) + scale_x_continuous(breaks = seq(1990, 2024, 4)), "rpys", COL1, 2.3)
tt <- fieldByYear(MK, field = "DE", min.freq = 5, n.items = 3, graph = FALSE)
save_csv(tt$df_graph, "trend_topics")
save_gg(ieee(tt$graph) + scale_size(range = c(1, 4)) + theme(legend.position = "bottom"), "trend_topics", COL1, 3.3)

# --- SYNTHESIS: conceptual structure ----------------------------------------
co <- biblioNetwork(MK, analysis = "co-occurrences", network = "author_keywords", sep = ";")
save_net("cooccurrence_network", COL2, 4.6, co, normalize = "association", n = 50, type = "fruchterman",
         cluster = "louvain", size.cex = TRUE, size = 12, labelsize = 0.55, edges.min = 3, remove.isolates = TRUE)

tm <- thematicMap(MK, field = "DE", n = 250, minfreq = 5, cluster = "louvain", n.labels = 3, repel = TRUE)
save_csv(tm$clusters, "thematic_map_clusters"); save_csv(tm$words, "thematic_map_words")
save_gg(ieee(tm$map, label = 5, axis = FALSE) + scale_radius(range = c(3, 16)), "thematic_map", COL1, 3.4)

te <- thematicEvolution(MK, field = "DE", years = c(2019, 2022), n = 250, minFreq = 2, cluster = "louvain")
save_csv(te$Data, "thematic_evolution_links")
save_csv(as.data.frame(te$Nodes), "thematic_evolution_themes")
save_widget(plotThematicEvolution(Nodes = te$Nodes, Edges = te$Edges), "thematic_evolution", COL2, 5.0,
            margin = list(l = 45, r = 45, t = 34, b = 40))

pdf(NULL)
cs <- conceptualStructure(M, field = "ID", method = "MCA", minDegree = 20, clust = "auto",
                          k.max = 5, stemming = FALSE, labelsize = 8, documents = 10, graph = FALSE)
invisible(dev.off())
save_csv(data.frame(term = row.names(cs$km.res$data.clust), cs$km.res$data.clust), "factorial_map_terms")
save_gg(ieee(cs$graph_terms, label = 6.5), "factorial_map", COL2, 4.6)

# --- SYNTHESIS: intellectual structure ---------------------------------------
cc <- biblioNetwork(M, analysis = "co-citation", network = "references", sep = ";")
save_net("cocitation_network", COL2, 4.6, cc, normalize = "association", n = 50, type = "fruchterman",
         cluster = "louvain", size.cex = TRUE, size = 10, labelsize = 0.55, edges.min = 2, remove.isolates = TRUE)

set.seed(1234) # histPlot() uses a random layout
hn <- histNetwork(M, min.citations = 1, sep = ";", verbose = FALSE)
hp <- histPlot(hn, n = 30, size = 2, labelsize = 2.1, verbose = FALSE)
save_csv(hp$graph.data, "historiograph_documents")
gh <- ieee(hp$g)
# histPlot() draws each name once per link, in pale red: draw it once, dark, and move overlapping names apart
gh$layers <- Filter(function(l) !inherits(l$geom, "GeomText"), gh$layers)
gh <- gh + ggrepel::geom_text_repel(aes(x = x, y = y, label = id), inherit.aes = FALSE, seed = 1234,
  data = function(d) d[!duplicated(d[c("id", "x", "y")]), ], size = 2.1, colour = "grey15",
  direction = "y", nudge_y = 0.015, box.padding = 0.08, point.padding = 0, segment.size = 0.15, max.overlaps = Inf)
save_gg(gh + theme(axis.text.y = element_blank()) + coord_cartesian(clip = "off") +
          theme(plot.margin = margin(2, 12, 2, 22)), "historiograph", COL2, 4.4)

cm <- couplingMap(MK, analysis = "documents", field = "CR", n = 300, impact.measure = "global",
                  minfreq = 5, size = 0.5, label.term = "DE", n.labels = 3, repel = TRUE, cluster = "louvain")
save_csv(cm$clusters, "coupling_map_clusters"); save_csv(cm$data, "coupling_map_documents")
save_gg(ieee(cm$map, label = 5, axis = FALSE) + scale_radius(range = c(5, 16)), "coupling_map", COL1, 3.0)

# --- SYNTHESIS: social structure ---------------------------------------------
an <- biblioNetwork(MA, analysis = "collaboration", network = "authors", sep = ";")
# networkPlot(n = 50) ranks by number of co-authors, which selects the authors of one
# paper with dozens of names; the paper uses the 50 authors with the most papers
top <- order(-Matrix::diag(an), colnames(an))[1:50]
an <- an[top, top]
save_net("author_collaboration", COL2, 4.2, an, normalize = "association", n = 50, type = "auto",
         cluster = "louvain", size.cex = TRUE, size = 8, labelsize = 0.6, remove.isolates = TRUE)
cn <- biblioNetwork(M, analysis = "collaboration", network = "countries", sep = ";")
save_net("country_collaboration", COL1, 3.0, cn, normalize = "association", n = 30, type = "auto",
         cluster = "louvain", size.cex = TRUE, size = 14, labelsize = 0.5, remove.isolates = TRUE)

writeLines(c(R.version.string, paste(c("bibliometrix", "ggplot2", "igraph", "plotly", "htmlwidgets", "webshot2"),
  vapply(c("bibliometrix", "ggplot2", "igraph", "plotly", "htmlwidgets", "webshot2"),
         function(p) as.character(packageVersion(p)), ""))), file.path(out, "versions.txt"))
cat("bibliometrix outputs written to", out, "\n")
