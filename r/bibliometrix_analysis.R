# Cross-check in bibliometrix (R) of the analyses computed by scripts/05_analyse.py
# ---------------------------------------------------------------------------
# The Python pipeline re-implements the bibliometrix definitions so that every
# number can be regenerated without the GUI. This script runs the original
# bibliometrix functions on the same exported corpus, with the same settings,
# so the two can be compared (cluster borders may differ slightly: Louvain is
# randomised and both implementations fix their own seed).
#
# Requirements: R >= 4.3, install.packages(c("bibliometrix", "yaml"))
# Input:        data/processed/corpus_bibliometrix_scopus.csv  (make corpus)
# Usage:        Rscript r/bibliometrix_analysis.R      (from the repository root)
# Output:       outputs/bibliometrix/*.png and *.csv
#
# The same file can be loaded in biblioshiny:  library(bibliometrix); biblioshiny()
# -> Data -> Import or Load -> Import raw file(s) -> Scopus, CSV.

suppressPackageStartupMessages({
  library(bibliometrix)
  library(yaml)
})

out <- file.path("outputs", "bibliometrix")
dir.create(out, recursive = TRUE, showWarnings = FALSE)
save_plot <- function(p, name, w = 9, h = 6) {
  png(file.path(out, paste0(name, ".png")), width = w, height = h, units = "in", res = 200)
  print(p)
  dev.off()
}

# --- data -----------------------------------------------------------------
M <- convert2df("data/processed/corpus_bibliometrix_scopus.csv", dbsource = "scopus", format = "csv")
M <- metaTagExtraction(M, Field = "AU_CO", sep = ";")
M <- metaTagExtraction(M, Field = "AU1_CO", sep = ";")
cat("documents:", nrow(M), "\n")

# keyword cleaning: same synonyms / terms to remove as config/keyword_cleaning.yaml
kc <- read_yaml("config/keyword_cleaning.yaml")
synonyms <- vapply(names(kc$synonyms),
                   function(k) paste(c(k, unlist(kc$synonyms[[k]])), collapse = ";"), character(1))
remove_terms <- unlist(kc$remove)

# --- performance analysis -------------------------------------------------
res <- biblioAnalysis(M, sep = ";")
s <- summary(res, k = 10, pause = FALSE, verbose = FALSE)
write.csv(s$MainInformationDF, file.path(out, "main_information.csv"), row.names = FALSE)
write.csv(s$MostRelSources, file.path(out, "most_relevant_sources.csv"), row.names = FALSE)

annual <- as.data.frame(table(M$PY)); names(annual) <- c("PY", "n"); annual$PY <- as.numeric(as.character(annual$PY))
lc <- lifeCycle(annual, forecast_years = 6, plot = FALSE)
capture.output(print(lc$parameters), file = file.path(out, "life_cycle.txt"))

save_plot(threeFieldsPlot(M, fields = c("SO", "DE", "AU_CO"), n = c(10, 12, 10)), "three_field")
br <- bradford(M); write.csv(br$table, file.path(out, "bradford.csv"), row.names = FALSE)
lt <- lotka(res);  capture.output(str(lt[setdiff(names(lt), "g")]), file = file.path(out, "lotka.txt"))

# --- documents ------------------------------------------------------------
lcs <- localCitations(M, fast.search = FALSE, sep = ";")
write.csv(lcs$Papers, file.path(out, "local_cited_documents.csv"), row.names = FALSE)
rp <- rpys(M, sep = ";", timespan = c(1990, 2024), graph = FALSE)
write.csv(rp$rpysTable, file.path(out, "rpys.csv"), row.names = FALSE)
tt <- fieldByYear(M, field = "DE", min.freq = 5, n.items = 3, synonyms = synonyms,
                  remove.terms = remove_terms, graph = FALSE)
write.csv(tt$df, file.path(out, "trend_topics.csv"), row.names = FALSE)

# --- SYNTHESIS: conceptual structure ----------------------------------------
co <- biblioNetwork(M, analysis = "co-occurrences", network = "author_keywords", sep = ";",
                    synonyms = synonyms, remove.terms = remove_terms)
net <- networkPlot(co, normalize = "association", n = 50, Title = "Keyword co-occurrence",
                   type = "fruchterman", cluster = "louvain", size.cex = TRUE, labelsize = 0.8,
                   edges.min = 3, remove.isolates = TRUE, verbose = FALSE)
save_plot(net$graph, "cooccurrence_network")

tm <- thematicMap(M, field = "DE", n = 250, minfreq = 5, synonyms = synonyms,
                  remove.terms = remove_terms, cluster = "louvain", n.labels = 3, repel = TRUE)
save_plot(tm$map, "thematic_map")
write.csv(tm$clusters, file.path(out, "thematic_map_clusters.csv"), row.names = FALSE)

te <- thematicEvolution(M, field = "DE", years = c(2019, 2022), n = 250, minFreq = 2,
                        synonyms = synonyms, remove.terms = remove_terms, cluster = "louvain")
htmlwidgets_ok <- requireNamespace("htmlwidgets", quietly = TRUE)
if (htmlwidgets_ok) {
  htmlwidgets::saveWidget(plotThematicEvolution(Nodes = te$Nodes, Edges = te$Edges),
                          file.path(normalizePath(out), "thematic_evolution.html"))
}

cs <- conceptualStructure(M, field = "ID", method = "MCA", minDegree = 20, clust = "auto",
                          k.max = 5, stemming = FALSE, labelsize = 8, documents = 10, graph = FALSE)
save_plot(cs$graph_terms, "factorial_map")

# --- SYNTHESIS: intellectual structure ---------------------------------------
cc <- biblioNetwork(M, analysis = "co-citation", network = "references", sep = ";")
ccp <- networkPlot(cc, normalize = "association", n = 50, Title = "Co-citation network",
                   type = "fruchterman", cluster = "louvain", size.cex = TRUE, labelsize = 0.7,
                   edges.min = 2, remove.isolates = TRUE, verbose = FALSE)
save_plot(ccp$graph, "cocitation_network")

hn <- histNetwork(M, min.citations = 1, sep = ";")
save_plot(histPlot(hn, n = 30, size = 5, labelsize = 3, verbose = FALSE)$g, "historiograph", w = 12, h = 6)

cm <- couplingMap(M, analysis = "documents", field = "CR", n = 300, impact.measure = "global",
                  minfreq = 5, size = 0.5, label.term = "DE", repel = TRUE, cluster = "louvain")
save_plot(cm$map, "coupling_map")

# --- SYNTHESIS: social structure ---------------------------------------------
au <- biblioNetwork(M, analysis = "collaboration", network = "authors", sep = ";")
save_plot(networkPlot(au, normalize = "association", n = 50, Title = "Author collaboration",
                      type = "auto", cluster = "louvain", size.cex = TRUE, labelsize = 0.7,
                      remove.isolates = TRUE, verbose = FALSE)$graph, "collaboration_authors")
cn <- biblioNetwork(M, analysis = "collaboration", network = "countries", sep = ";")
save_plot(networkPlot(cn, normalize = "association", n = 30, Title = "Country collaboration",
                      type = "auto", cluster = "louvain", size.cex = TRUE, labelsize = 0.8,
                      remove.isolates = TRUE, verbose = FALSE)$graph, "collaboration_countries")

cat("bibliometrix outputs written to", out, "\n")
