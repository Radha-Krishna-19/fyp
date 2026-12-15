/* =====================================================================
   glossary-data.js — every term and symbol this project uses, defined.

   WHY THIS FILE EXISTS
   A reader who does not already know what a "labelled quotient graph" is
   cannot learn it from a sentence that uses the phrase in passing. The site
   is meant to take someone from no background to understanding the result,
   and that is only possible if every term is defined AT THE POINT it first
   appears rather than in an appendix nobody reaches.

   HOW IT IS USED
   glossary.js scans each page, finds the first occurrence of each term in the
   prose, and marks it up so the definition is one hover or tap away. It also
   builds the notation table at the top of the mathematical pages, and the
   full A-Z on glossary.html. One source, three surfaces — so a definition
   cannot say different things in different places.

   WRITING RULES FOR THE DEFINITIONS BELOW
   1. No circularity. "A quotient graph is a graph formed by taking a
      quotient" teaches nothing.
   2. Define in terms of things defined EARLIER in the reading order. Each
      entry declares its prerequisites so the ordering can be checked.
   3. Say what it is FOR, not only what it is. A reader needs to know why the
      concept was invented before the formal definition will stick.
   4. Where a symbol has a typical value in this project, give it. Abstract
      quantities become concrete the moment you see a real number.
   ===================================================================== */

window.GLOSSARY = [

/* ---------------------------------------------------------------- chemistry */
{ term: 'metal-organic framework', aka: ['MOF', 'MOFs', 'metal–organic framework'],
  group: 'Chemistry', needs: [],
  short: 'A crystal built from metal clusters joined by organic struts, with regular holes running through it.',
  long: 'Think of a scaffold. The joints are small clusters of metal atoms; the beams are rigid organic molecules. They assemble into a repeating three-dimensional structure that is mostly empty space — a gram of some MOFs has the surface area of a football pitch. That void is the point: gases can be stored in it, separated by it, or catalysed inside it. Change the joints or the beams and you change the shape of the holes, so MOFs are designed rather than discovered.' },

{ term: 'node', aka: ['nodes', 'SBU', 'secondary building unit'],
  group: 'Chemistry', needs: ['metal-organic framework'],
  short: 'The inorganic joint of the framework — a small cluster of metal atoms plus the oxygens holding it together.',
  long: 'Also called a secondary building unit (SBU). In UiO-66 the node is Zr₆O₄(OH)₄, a cluster of six zirconium atoms; in MOF-5 it is Zn₄O. The node determines how many struts can attach and at what angles, which is what fixes the overall geometry of the crystal. Identifying nodes correctly from a crystal structure is the first hard problem in this project.' },

{ term: 'linker', aka: ['linkers'],
  group: 'Chemistry', needs: ['metal-organic framework', 'node'],
  short: 'The organic strut connecting two nodes — usually a rigid carbon molecule with a binding group at each end.',
  long: 'The commonest is terephthalate: a benzene ring with a carboxylate (–COO⁻) at each end. Each carboxylate grips a metal node. Make the linker longer and the pores get bigger; add a side group and you change the chemistry inside the pore without changing the topology.' },

{ term: 'coordination number', aka: ['coordination', 'c.n.'],
  group: 'Chemistry', needs: ['node', 'linker'],
  short: 'How many neighbours a block has — for a node, the number of linkers attached to it.',
  long: 'The single most useful check on whether a decomposition is correct, because published crystallography reports it. UiO-66 nodes have coordination 12; MOF-5 has 6; HKUST-1 paddlewheels have 4. If your computed graph disagrees with the literature, the graph is wrong and every number derived from it is meaningless. This is why the site validates coordination numbers before computing any spectrum.' },

{ term: 'CIF', aka: ['CIF file', 'crystallographic information file', '.cif'],
  group: 'Chemistry', needs: [],
  short: 'The standard file describing a crystal: cell dimensions, symmetry operations, and atom positions. It contains no bonds.',
  long: 'This is the most important fact about the format for this project. A CIF tells you where the atoms are and nothing about which are bonded to which. Every bond used anywhere here was inferred computationally from distances. That inference is a judgement call with a tolerance, which is why two depositions of the same material can produce slightly different graphs.' },

{ term: 'unit cell', aka: ['cell'],
  group: 'Chemistry', needs: ['CIF'],
  short: 'The smallest box that, repeated in all directions, reproduces the whole crystal.',
  long: 'Described by three edge lengths (a, b, c) and three angles (α, β, γ). Everything in a crystal structure file is expressed relative to this box. Because the crystal repeats, an atom near one face is a close neighbour of an atom near the opposite face — which is why bond searching has to look outside the box.' },

{ term: 'fractional coordinates',
  group: 'Chemistry', needs: ['unit cell'],
  short: 'An atom’s position given as a fraction along each cell edge rather than as a distance.',
  long: 'A position of (0.5, 0.5, 0.5) means the centre of the cell whatever its size or shape. Convenient for storage and unchanged by rescaling, but useless for measuring distance until multiplied by the cell matrix — the cell is generally not a cube, so 0.1 along one edge is not the same number of ångströms as 0.1 along another.' },

{ term: 'periodic boundary conditions', aka: ['PBC', 'periodic'],
  group: 'Chemistry', needs: ['unit cell'],
  short: 'Treating the cell as if it repeats forever, so an atom leaving one face re-enters through the opposite one.',
  long: 'A crystal is not a box of atoms floating in space; it is a pattern repeated without end. Ignoring that is the single most common way to get a MOF graph wrong: bonds that cross a cell wall simply vanish, and the framework falls apart into disconnected fragments.' },

{ term: 'minimum image convention', aka: ['minimum image'],
  group: 'Chemistry', needs: ['periodic boundary conditions'],
  short: 'When measuring a distance, use the nearest copy of the second atom across all neighbouring cells.',
  long: 'Every atom exists in infinitely many copies, one per repeat of the cell. The physically meaningful distance is to the closest one. In practice you search the 27 cells formed by offsets of −1, 0 and +1 in each direction; a chemical bond is at most about 3 Å and every cell edge here is far longer, so a bond can never reach past an immediately adjacent cell.' },

{ term: 'covalent radius', aka: ['covalent radii'],
  group: 'Chemistry', needs: [],
  short: 'Half the typical distance between two bonded atoms of the same element — the effective size of an atom for bonding.',
  long: 'Used as the bonding test: two atoms are treated as bonded if they are closer than the sum of their radii, times a tolerance. This project uses ×1.30 when either atom is a metal, because metal–ligand bonds are genuinely longer and softer, and ×1.15 otherwise. Values come from the Cordero 2008 table.' },

{ term: 'topology', aka: ['net', 'RCSR net'],
  group: 'Chemistry', needs: ['node', 'linker'],
  short: 'The connection pattern of a framework, stripped of all chemistry — the shape of the wiring diagram.',
  long: 'Standard nets have three-letter codes: **pcu** is the simple cubic pattern of MOF-5, **fcu** the face-centred pattern of UiO-66, **tbo** that of HKUST-1, **sod** the sodalite cage of ZIF-8. Two frameworks with completely different chemistry can share a topology, which is exactly why a connectivity-only descriptor might transfer between them.' },

{ term: 'hMOF', aka: ['hMOFs', 'hypothetical MOF'],
  group: 'Chemistry', needs: ['metal-organic framework'],
  short: 'A computer-generated candidate framework, assembled from a library of real building blocks but never actually made.',
  long: 'Chemically reasonable — real components, real bonding rules — and the class of structure that generative models are trained on. But nobody has synthesised one. The 77 frameworks behind the main result here are all hMOF entries, which is why this site never describes them as experimental.' },

{ term: 'CoRE MOF',
  group: 'Chemistry', needs: ['metal-organic framework'],
  short: 'A curated database of MOFs that have actually been synthesised, cleaned up so they can be computed on.',
  long: '"Computation-Ready Experimental". Structures come from the Cambridge Structural Database, with disorder resolved and solvent molecules removed so simulations see the empty framework. This is the dataset the project needs and did not get on the first attempt.' },

/* ------------------------------------------------------------------- graphs */
{ term: 'graph', aka: ['graphs'],
  group: 'Graph theory', needs: [],
  short: 'A set of things (vertices) and a set of connections between them (edges). Nothing else.',
  long: 'Deliberately impoverished, and that is the strength: a graph keeps only *what is connected to what*, discarding distances, angles and identities. Anything you can prove about a graph therefore holds for every object with that connection pattern. A road map, a friendship network and a MOF are all graphs.' },

{ term: 'vertex', aka: ['vertices', 'node (graph)'],
  group: 'Graph theory', needs: ['graph'],
  short: 'One of the things a graph connects. Here, one building block of the framework.',
  long: 'Confusingly, graph theory also calls these "nodes" — which collides with the chemical meaning of node (a metal cluster). This site says **vertex** for the graph object and **node** for the chemistry wherever the two could be confused.' },

{ term: 'edge', aka: ['edges'],
  group: 'Graph theory', needs: ['graph', 'vertex'],
  short: 'A connection between two vertices. Here, a chemical bond between two building blocks.',
  long: 'In this project every edge additionally carries a label recording which lattice translation it crosses — see labelled quotient graph. Without that label the graph of a crystal is wrong.' },

{ term: 'degree',
  group: 'Graph theory', needs: ['vertex', 'edge'],
  short: 'The number of edges attached to a vertex.',
  long: 'For a block in a MOF, its degree is its coordination number — so degree is the quantity checked against published crystallography. In UiO-66 the metal vertices have degree 12.' },

{ term: 'adjacency matrix', aka: ['A'],
  group: 'Graph theory', needs: ['graph', 'edge'],
  short: 'A square table where entry (i, j) is 1 if vertices i and j are connected and 0 otherwise.',
  long: 'The standard way to hand a graph to linear algebra. For an undirected graph it is symmetric. Everything spectral — eigenvalues, centrality, the Laplacian — starts here.' },

{ term: 'connected component', aka: ['component', 'components'],
  group: 'Graph theory', needs: ['graph', 'vertex', 'edge'],
  short: 'A maximal set of vertices each reachable from every other by following edges. A graph that is all one piece has exactly one.',
  long: 'If a graph has more than one component, at least two parts of it are not joined by any path at all — a genuine break, not just a long way round. This project checks the component count of every coarse-grained supercell graph rather than assuming it is 1: a replicated quotient graph should always come out as one piece, so a count above 1 signals a bug in the replication, not a property of the framework.' },

{ term: 'diameter', aka: ['graph diameter'],
  group: 'Graph theory', needs: ['graph', 'vertex', 'edge'],
  short: 'The longest shortest path in the graph — pick the two vertices that are farthest apart in hops, and count how many edges separate them.',
  long: 'A graph-theory term, not a physical or spatial one: it is measured in edges crossed, not in Ångströms, even though this project also reports physical sizes such as pore diameter elsewhere. Between any two vertices there may be many paths; the *shortest* one is the fewest hops needed to get from one to the other, and the diameter is the largest such shortest-path length over every pair of vertices in the graph. It matters here because it caps how far the box-covering sweep can meaningfully grow a box: a box cannot have a radius larger than the graph itself, so the diameter sets the top of the radius range the spectrum is fitted over. This project fits radii only out to half the diameter (`WINDOW_FRAC = 0.5`), because near the full diameter a graph is covered by only one or two giant boxes and the fit is decided almost entirely by whichever one happens to be largest — restricting to half the diameter keeps every fitted point in the range where several boxes still exist to average over. Checked directly (`code/spectrum_pipeline/_test_window_frac.py`), this keeps Δα’s growth with supercell size gentler at every step tested, though it does not stop the growth outright.' },

{ term: 'clustering coefficient', aka: ['average clustering', 'transitivity'],
  group: 'Graph theory', needs: ['graph', 'vertex', 'edge', 'degree'],
  short: 'The fraction of a vertex’s neighbours that are also neighbours of each other, averaged over all vertices — how often "a friend of a friend is a friend".',
  long: 'A triangle exists whenever two neighbours of a vertex are themselves connected. The clustering coefficient counts, for each vertex, how many of the possible triangles through it actually exist, then averages that fraction across the graph. Coarse-grained MOF quotient graphs tend to have low clustering, because building blocks mostly link in an open, tree-like or ring-like way rather than in tight triangles — a high value would be the unusual case worth explaining.' },

{ term: 'assortativity', aka: ['degree assortativity', 'degree-degree correlation'],
  group: 'Graph theory', needs: ['graph', 'edge', 'degree'],
  short: 'The correlation between the degrees of the two endpoints of an edge, across every edge in the graph. Positive: high-degree vertices connect to other high-degree vertices. Negative: they connect to low-degree ones.',
  long: 'Ranges from −1 to +1, the same scale as an ordinary correlation coefficient, because that is what it is — computed on the pairs of degrees at either end of every edge. A network where hubs mostly attach to non-hubs (a star, or a bipartite-like network of few high-degree nodes and many low-degree linkers) is strongly negative. Most of the coarse-grained MOF graphs in this project are exactly that shape: one high-degree metal-cluster kind wired to many low-degree linkers, so assortativity near −1 is the expected signature of the architecture, not an anomaly.' },

{ term: 'heterogeneity', aka: ['degree heterogeneity', 'coefficient of variation', 'CV', 'degree entropy'],
  group: 'Graph theory', needs: ['degree'],
  short: 'How spread out the degree values in a graph are. Two common measures: the coefficient of variation (standard deviation divided by the mean) and the normalised Shannon entropy of the degree distribution (0 = every vertex has the same degree, 1 = as spread out as the number of distinct degree values allows).',
  long: 'A perfectly regular graph — every vertex the same degree — has zero heterogeneity by both measures. A graph mixing a few very high-degree hubs with many low-degree vertices scores high on both. This project uses heterogeneity to test whether a claimed structural class (such as a Narrow/Medium/Wide split by spectrum width) reflects a real difference in how connectivity is distributed, or whether two graphs with identical heterogeneity — meaning they are the same graph — were nonetheless given different labels.' },

{ term: 'labelled quotient graph', aka: ['quotient graph'],
  group: 'Graph theory', needs: ['graph', 'periodic boundary conditions', 'edge'],
  short: 'The graph of one unit cell, where each edge records which neighbouring cell it reaches into.',
  long: 'The correct way to represent an infinite periodic structure in finite memory. One vertex per block in the cell; an edge is a triple (block A, block B, translation t) where t is an integer vector such as (1, 0, 0) meaning "one cell over". Drop the translations and UiO-66’s twelve distinct connections collapse into a single self-loop, reporting coordination 1 instead of 12. That failure is shown live on the network page.' },

{ term: 'supercell', aka: ['supercell expansion'],
  group: 'Graph theory', needs: ['unit cell', 'labelled quotient graph'],
  short: 'Several unit cells stacked together and treated as one larger cell.',
  long: 'Needed because a single cell is too small to measure how a structure grows. A primitive cell might hold seven blocks, which gives two or three usable radii — far too few to fit a power law over. This project expands every structure until each lattice direction exceeds 48 Å, which is also what makes different frameworks comparable rather than differing by size.' },

{ term: 'centrality',
  group: 'Graph theory', needs: ['graph', 'vertex'],
  short: 'Any measure of how structurally important a vertex is.',
  long: 'Several definitions exist because "important" means different things: most connections (degree), connected to well-connected others (eigenvector), lies on many shortest paths (betweenness). In a defect-free crystal all of them are degenerate — every block of the same kind is identical by symmetry, so none is more central than another. That is a genuine finding about crystals, not a bug.' },

{ term: 'eigenvector centrality',
  group: 'Graph theory', needs: ['centrality', 'adjacency matrix'],
  short: 'A vertex is important if its neighbours are important — defined self-referentially and solved as an eigenvector.',
  long: 'Formally the principal eigenvector of the adjacency matrix. Distinguishes a vertex with three well-connected neighbours from one with three isolated neighbours, which plain degree cannot.' },

{ term: 'betweenness',
  group: 'Graph theory', needs: ['centrality'],
  short: 'The fraction of all shortest paths that pass through a given vertex.',
  long: 'High betweenness marks a bottleneck: remove it and many pairs of vertices have to take a longer route. In a framework it identifies the blocks whose loss would most disrupt transport through the pore network.' },

{ term: 'Laplacian', aka: ['graph Laplacian', 'L = D − A'],
  group: 'Graph theory', needs: ['adjacency matrix', 'degree'],
  short: 'The matrix L = D − A, where D holds the degrees on its diagonal and A is the adjacency matrix.',
  long: 'Its eigenvalues describe how the graph is connected, and they do not depend on how the vertices happen to be numbered — so two structures with the same wiring give the same spectrum whatever order the atoms appear in the file. That invariance is what makes it usable as a fingerprint.' },

{ term: 'algebraic connectivity', aka: ['λ₂', 'lambda_2'],
  group: 'Graph theory', needs: ['Laplacian'],
  short: 'The second-smallest Laplacian eigenvalue. Larger means harder to break the graph into two pieces.',
  long: 'The smallest eigenvalue of a Laplacian is always exactly 0. The second one measures robustness. In this project, removing a single linker from HKUST-1 drops λ₂ from 1.438 to 1.186 — the framework is measurably weaker, and the number says by how much.' },

/* ------------------------------------------------------- fractals and maths */
{ term: 'fractal',
  group: 'Fractals', needs: [],
  short: 'An object that looks similar at many different scales, and whose size grows with a non-whole-number exponent.',
  long: 'Double the radius around a point in a solid cube and you enclose 8× the material — exponent 3, an ordinary dimension. For a fractal that exponent is not a whole number. It measures how densely the object fills the space it sits in.' },

{ term: 'multifractal',
  group: 'Fractals', needs: ['fractal'],
  short: 'An object that needs many different exponents to describe it, because different regions grow at different rates.',
  long: 'A single fractal dimension is one number for the whole object. A multifractal needs a *spectrum* of them, because a dense region and a sparse region scale differently. A framework with uniform pores everywhere is close to monofractal; one with a mix of tight and open regions is strongly multifractal. Measuring how spread out those exponents are is exactly what Δα does.' },

{ term: 'box growing', aka: ['box-growing'],
  group: 'Fractals', needs: ['graph', 'fractal'],
  short: 'Centre a ball on one vertex, grow its radius one hop at a time, and count how many vertices fall inside.',
  long: 'Written M_i(r) — the number of vertices within r hops of vertex i. How fast M grows with r is how fast the network expands as seen from that vertex. Deterministic: no randomness, so the same graph always gives the same curve. This is the published method’s alternative to box *covering*, which tries to tile the whole graph with boxes and needs random restarts.' },

{ term: 'box-covering', aka: ['box covering', 'box-covering trial'],
  group: 'Fractals', needs: ['graph', 'fractal', 'box growing'],
  short: 'Tile the whole graph with non-overlapping boxes of a fixed radius, so every vertex belongs to exactly one box, then read off each box’s size.',
  long: 'Centres are visited in a random order; each claims every still-unclaimed vertex within the chosen radius, so the boxes partition the graph. Because minimum box-covering is NP-hard, the greedy version used throughout this project is run many times with different random centre orders — a "box-covering trial" — and the results averaged. This is the method actually used everywhere in this project except the paper-comparison module, in place of box *growing*, which the source paper itself specifies but which needs a deterministic distance matrix that is more expensive to build at the graph sizes used here.' },

{ term: 'influential nodes', aka: ['influential blocks', 'influential'],
  group: 'Fractals', needs: ['degree', 'box growing'],
  short: 'The most connected vertices — here the top 10% by degree — from which the growth measurement is taken.',
  long: 'The published method reads the spectrum only at these vertices rather than at all of them, on the argument that they dominate the structure’s behaviour. One subtlety cost this project a great deal of time: you must measure *at* the influential vertices while growing through the **whole** graph. Restricting the graph itself to influential vertices leaves zero edges, because in a MOF the high-degree blocks are metal clusters and metal clusters never bond directly to one another.' },

{ term: 'partition function', aka: ['𝒫_q', 'Z(q,r)'],
  group: 'Fractals', needs: ['box growing', 'q'],
  short: 'The sum of every measured share raised to the power q — a single number summarising the whole distribution at scale r.',
  long: 'Each influential vertex i gets a share p_i(r) = M_i(r) / N of the network at radius r. The partition function is 𝒫_q(r) = Σ p_i(r)^q. The exponent q acts as a magnifying glass: it is one number that can be tuned to emphasise crowded regions or sparse ones.' },

{ term: 'q', aka: ['distortion exponent'],
  group: 'Fractals', needs: [],
  short: 'The knob that decides which parts of the structure the measurement pays attention to.',
  long: 'Raising each share to the power q changes what dominates the sum. Large positive q makes big shares overwhelm small ones, so the result describes the densest regions. Large negative q does the reverse and describes the sparsest. At q = 0 every vertex counts equally. This project sweeps q from −10 to +10 in 41 steps; sweeping q is what turns one number into a spectrum.' },

{ term: 'τ(q)', aka: ['tau', 'tau(q)', 'mass exponent'],
  group: 'Fractals', needs: ['partition function', 'q'],
  short: 'How fast the partition function grows with scale, at each setting of q.',
  long: 'Defined by 𝒫_q(r) ∝ (r/r_N)^τ(q), so τ(q) = ln 𝒫_q(r) / ln(r/r_N). **It must be fitted through the origin.** Using an ordinary least-squares slope with a free intercept produced spectra with no apex for all 77 frameworks in this project — mathematically invalid, yet each individual curve looked plausible. If τ is linear in q the object is a simple fractal; if it curves, it is multifractal.' },

{ term: 'Legendre transform',
  group: 'Fractals', needs: ['τ(q)'],
  short: 'The standard operation converting τ(q) into the pair (α, f(α)).',
  long: 'Concretely: α = dτ/dq and f(α) = qα − τ. It re-describes the same information in a more interpretable frame — instead of "how does the sum scale at each q", you get "how much of the structure has each growth rate". The same transform relates energy and temperature in thermodynamics.' },

{ term: 'α', aka: ['alpha', 'singularity strength', 'local scaling exponent'],
  group: 'Fractals', needs: ['Legendre transform'],
  short: 'The local growth exponent — how fast the neighbourhood of a particular kind of vertex expands.',
  long: 'Small α means a densely packed neighbourhood; large α a sparse one. A simple fractal has one value of α everywhere. A multifractal has a range, and the width of that range is the descriptor this project is built on.' },

{ term: 'f(α)', aka: ['f(alpha)', 'singularity spectrum'],
  group: 'Fractals', needs: ['α'],
  short: 'How much of the structure grows at each rate α — the fractal dimension of the set of vertices with that α.',
  long: 'Plotted against α it should form an inverted parabola, peaking at the most common growth rate, which occurs at q = 0. If your curve has no apex, the τ fit is wrong — that is precisely the defect this project found and corrected.' },

{ term: 'Δα', aka: ['delta alpha', 'Delta-alpha', 'spectrum width', 'width'],
  group: 'Fractals', needs: ['α', 'f(α)'],
  short: 'The width of the spectrum, α_max − α_min. Intended as the headline descriptor of this project; withdrawn, see below.',
  long: 'Intended to measure how varied the framework’s connectivity is: small Δα means every part of the pore network grows at much the same rate, large Δα means the structure mixes dense and sparse regions. Across the 77 hypothetical frameworks Δα as originally computed fell in 1.11–1.25 — but that number is withdrawn: it does not converge as the supercell grows, at any tested range of the distortion exponent q, and it was in fact computed on the atomic graph rather than the coarse-grained graph this project otherwise uses. See the Results page and docs/project_notes.md.' },

{ term: 'α₀', aka: ['alpha_0', 'alpha zero'],
  group: 'Fractals', needs: ['α', 'f(α)'],
  short: 'The α at the peak of the spectrum — the typical growth rate of the structure.',
  long: 'Where Δα says how varied the framework is, α₀ says what it is like on average. Different metals give different node coordination, which should shift α₀ — so it is the descriptor most likely to separate chemical families.' },

{ term: 'asymmetry', aka: ['A', 'spectrum asymmetry'],
  group: 'Fractals', needs: ['α', 'α₀'],
  short: 'Whether the spectrum leans left or right: A = ln[(α₀ − α_min) / (α_max − α₀)].',
  long: 'A > 0 means common structural motifs dominate the spectrum; A < 0 means rare ones do. All 77 frameworks here have A between −1.51 and −1.04 as originally computed — but, like Δα itself, this was measured on the withdrawn atomic-graph spectra (see Δα), so read the sign as a property of that computation, not yet as a settled property of the frameworks.' },

/* ------------------------------------------------------------- statistics */
{ term: 'confound', aka: ['confounding', 'confounded'],
  group: 'Statistics', needs: [],
  short: 'A hidden third quantity that drives two others, making them look related when neither causes the other.',
  long: 'The central cautionary tale of this project. Δα appeared to correlate with pore diameter at r = −0.497. But Δα also rises with graph size, and larger graphs tend to have different pores — so the apparent relationship was mostly the size of the graph showing through twice.' },

{ term: 'partial correlation',
  group: 'Statistics', needs: ['confound'],
  short: 'The correlation remaining between two quantities once the influence of a third has been removed from both.',
  long: 'The tool that exposed the confound here. Controlling for graph size collapsed the Δα–pore correlation from −0.497 to +0.101, while size itself survived at +0.621. That is the difference between a finding and an artefact, and it is invisible unless you deliberately go looking.' },

{ term: 'R²', aka: ['R-squared', 'R2'],
  group: 'Statistics', needs: [],
  short: 'The share of variation in one quantity explained by a model of it. 0 is nothing, 1 is everything.',
  long: 'Used here to ask whether pore size adds anything beyond graph size. A size-only model reaches R² = 0.533; adding pore size takes it to 0.538 — an improvement of 0.005, which is nothing. That number is why the claim was withdrawn.' },

{ term: 'hold-out', aka: ['hold-out test', 'held out'],
  group: 'Statistics', needs: [],
  short: 'Setting some data aside, fitting on the rest, then checking the set-aside part.',
  long: 'Guards against describing your own dataset rather than discovering something general. If a band is defined using every framework you have, of course they all fall inside it; the test is whether frameworks excluded from the definition still land in the band.' },

/* ------------------------------------------------------- crystal shape (morphology page) */
{ term: 'crystal morphology', aka: ['morphology', 'morphologies', 'crystal habit'],
  group: 'Crystal shape', needs: ['unit cell'],
  short: 'The outer shape of a whole crystal particle, such as a cube, an octahedron or a plate.',
  long: 'One crystal contains billions of identical unit cells, and the same unit cell can be stacked into very different outer shapes. Which shape forms depends on how fast each crystal face grows: fast faces grow themselves out of existence, so the crystal ends up bounded by its slowest faces. The panel\'s second question asks for these shapes to be generated from the unit cell.' },

{ term: 'Miller indices', aka: ['Miller index'],
  group: 'Crystal shape', needs: ['unit cell'],
  short: 'Three integers (hkl) that name a family of parallel lattice planes by where they cut the cell axes.',
  long: 'A plane cutting the axes at a/h, b/k and c/l has indices (hkl). In a cubic crystal the six {100} planes bound a cube, the eight {111} planes an octahedron and the twelve {110} planes a rhombic dodecahedron, so naming the faces that survive is naming the shape.' },

{ term: 'systematic absence', aka: ['systematic absences', 'systematically absent'],
  group: 'Crystal shape', needs: ['Miller indices'],
  short: 'A family of planes that symmetry forbids, because identical planes sit halfway between its members.',
  long: 'Formally: (hkl) is absent when the space group has an operation (R, t) with hR = h and h&middot;t not an integer. For F-centred cubic crystals (MOF-5, HKUST-1, UiO-66) the indices must be all even or all odd, so (100) is absent and the first cube-face reflection is (200).' },

{ term: 'effective spacing', aka: ['d_eff'],
  group: 'Crystal shape', needs: ['systematic absence'],
  short: 'The true repeat distance perpendicular to a face, once forbidden plane families are removed.',
  long: 'If (hkl) is absent and n(hkl) is the first allowed multiple, the effective spacing is d/n. For MOF-5 (a = 25.87 &Aring;) the {111} planes have 14.93 &Aring; and the cube faces 12.93 &Aring;, not 25.87 &Aring;.' },

{ term: 'BFDH', aka: ['BFDH rule', 'BFDH law'],
  group: 'Crystal shape', needs: ['effective spacing', 'crystal morphology'],
  short: 'A rule (Bravais, Friedel, Donnay, Harker) that predicts a shape from the lattice alone: widely spaced planes grow slowly and survive.',
  long: 'Growth rate is taken as proportional to 1/d_eff. It needs only the unit cell and the space group, which is exactly the input the panel specified. It gives a truncated octahedron for every F-centred cubic MOF and a rhombic dodecahedron for ZIF-8.' },

{ term: 'Wulff construction', aka: ['Wulff shape'],
  group: 'Crystal shape', needs: ['crystal morphology'],
  short: 'The equilibrium shape built from the energy cost of each face: low-energy faces become large.',
  long: 'Each face is placed at a distance from the centre proportional to its surface energy, and the shape is the region inside all of them. It has the same mathematical form as the growth shape, so one polytope routine serves both. Planned for Phase 4 with force-field surface energies.' },

{ term: 'attachment number', aka: ['attachment numbers'],
  group: 'Crystal shape', needs: ['degree', 'crystal morphology'],
  short: 'The number of links a new node forms when it lands on a given crystal face; more links means faster growth.',
  long: 'On the pcu net of MOF-5 it is 1, 2 and 3 on (100), (110) and (111), which selects a cube. On the fcu net of UiO-66 it is 4, 5 and 3, which selects an octahedron. Chen et al. (Matter 2020) used the same count for UiO-67.' },

{ term: 'sphericity', aka: [],
  group: 'Crystal shape', needs: ['crystal morphology'],
  short: 'How close a solid is to a ball: 1 for a sphere, 0.806 for a cube, 0.846 for an octahedron.',
  long: 'Defined as &pi;<sup>1/3</sup>(6V)<sup>2/3</sup>/A for volume V and surface area A. Unlike the asphericity of the gyration tensor, which is zero for every shape with cubic symmetry, it separates the cube, the cuboctahedron and the octahedron.' },

{ term: 'polytope', aka: ['polytopes', 'convex polytope'],
  group: 'Crystal shape', needs: ['crystal morphology'],
  short: 'A solid bounded by flat faces, made by intersecting half-spaces; every growth or equilibrium crystal shape here is one.',
  long: 'Each face contributes one inequality n&middot;x &le; R. The set of points satisfying all of them is convex, and when the face normals point in every direction it is bounded (Proposition 3 on the Mathematics page). Changing the numbers R changes the solid continuously (Proposition 6).' },

{ term: 'periodic bond chain', aka: ['periodic bond chains', 'PBC', 'PBCs'],
  group: 'Crystal shape', needs: ['Miller indices', 'labelled quotient graph'],
  short: 'An unbroken chain of strong bonds that repeats with a lattice translation, running right through the crystal.',
  long: 'In the labelled quotient graph it is a cycle whose edge translations add up to a non-zero lattice vector &tau; (Proposition 11). It lies in face (hkl) when h&tau;<sub>1</sub> + k&tau;<sub>2</sub> + l&tau;<sub>3</sub> = 0.' },

{ term: 'F face', aka: ['F faces', 'S face', 'K face', 'F/S/K'],
  group: 'Crystal shape', needs: ['periodic bond chain'],
  short: 'Hartman–Perdok class of a crystal face: flat (F), stepped (S) or kinked (K), by how chains of bonds run inside one slice.',
  long: 'If the links inside one slice of thickness d_eff form a connected sheet (periodicity rank 2) the face is F, grows slowly and survives; chains in one direction give S; isolated pieces give K, which grows fastest and disappears. MOF-5 {100} and ZIF-8 {110} are F faces.' },

{ term: 'broken-bond surface energy', aka: ['broken bonds', 'broken-bond'],
  group: 'Crystal shape', needs: ['Wulff construction'],
  short: 'The number of links cut per unit area when the crystal is split along a face, used as a stand-in for its energy cost.',
  long: 'Counting each link as one unit of energy turns the Wulff construction into a pure graph calculation. For a nearest-neighbour fcc crystal it gives the classical ratio 2/&radic;3 between the {100} and {111} energies; for MOF-5 it gives a cube.' },

{ term: 'slab', aka: ['slabs'],
  group: 'Crystal shape', needs: ['Miller indices'],
  short: 'A layer of crystal a few nanometres thick, cut parallel to one face and surrounded by vacuum, used to compute that face\'s energy.',
  long: 'It is periodic within the face and finite across it, so it has two surfaces, a top and a bottom. The CHGNet runs here used slabs about 15&ndash;30 &Aring; thick (one or two framework layers) with 20 &Aring; of vacuum.' },

{ term: 'termination', aka: ['terminations'],
  group: 'Crystal shape', needs: ['slab'],
  short: 'Where exactly, within one repeat of the crystal, a face is cut, and therefore which atoms end up on the surface.',
  long: 'One face (hkl) can be cut at many depths, each exposing different groups. A crystal shows the cheapest termination. In MOFs the cheap cuts break few metal&ndash;ligand bonds and leave different groups on the two sides of the cut.' },

{ term: 'cleavage energy', aka: ['cleavage energies', 'cleavage bound'],
  group: 'Crystal shape', needs: ['slab', 'termination', 'Wulff construction'],
  short: 'Half the energy per area of the cheapest cut along a plane; an upper bound on the lowest surface energy of that face.',
  long: 'A cut makes two faces at once, so a slab gives only the sum of its two surface energies p. Half the smallest p over all terminations is the cleavage energy. Since p/2 is at least the smaller of the two, it can only overestimate the cheapest termination. Used here for the CHGNet runs, whose slab equations could not be solved for single terminations.' },

{ term: 'CHGNet', aka: [],
  group: 'Crystal shape', needs: ['slab'],
  short: 'A machine-learned interatomic potential that predicts energies and forces from atomic positions, trained on DFT calculations of inorganic materials.',
  long: 'It is much faster than DFT, so whole MOF slabs of 300&ndash;900 atoms can be relaxed on a GPU in minutes. It was trained without dispersion and not on MOF surfaces; on bulk crystals of our MOFs its forces are about eight times further from DFT than those of uMOF-MH.' },

{ term: 'dispersion', aka: ['van der Waals attraction', 'London dispersion'],
  group: 'Crystal shape', needs: ['CHGNet'],
  short: 'The weak attraction between atoms that are not bonded to each other, from the motion of their electrons. It holds molecules, chains and layers of a crystal together.',
  long: 'Many DFT calculations and CHGNet leave it out. In a MOF made of separate chains or layers, a cut between them breaks no bond, so without dispersion it costs almost nothing, and the surface energy can come out zero or below. That is why 20 of our 21 undefined shapes get a shape once dispersion is included.' },

{ term: 'D3 correction', aka: ['D3', 'DFT-D3', 'D3 add-on'],
  group: 'Crystal shape', needs: ['dispersion'],
  short: 'A standard formula (Grimme and co-workers) that adds dispersion to an energy that lacks it, from the distances between atoms.',
  long: 'We added it to the stored CHGNet energies of every slab, with Becke&ndash;Johnson damping and pairs up to 20 &Aring; apart. It gives 19 of the 21 undefined MOFs a shape.' },

{ term: 'hydrogen bond', aka: ['hydrogen bonds', 'O–H···O'],
  group: 'Crystal shape', needs: ['dispersion'],
  short: 'An attraction between a hydrogen atom bonded to oxygen (or nitrogen) and a second oxygen nearby, about 1.6&ndash;2.0 &Aring; away; weaker than a bond, stronger than dispersion.',
  long: 'qmof-36b3041 is made of layers held together only by hydrogen bonds. One bond finder counts them as bonds, ours does not, which is why the two disagreed on whether it is a 3D framework.' },

{ term: 'MACE-MP-0', aka: ['MACE'],
  group: 'Crystal shape', needs: ['CHGNet'],
  short: 'A second machine-learned potential, built differently from CHGNet but trained on the same kind of data (Materials Project, no dispersion).',
  long: 'We use it as a check: if it agrees with CHGNet, a result does not depend on how one network was built. It cannot test the shared training data.' },

{ term: 'uMOF', aka: ['uMOF data set'],
  group: 'Crystal shape', needs: ['dispersion'],
  short: 'A 2026 data set of about 20,000 MOFs from QMOF, computed with a newer DFT method that includes dispersion (r&sup2;SCAN-D4).',
  long: '189 of our MOFs are in it, as slightly shaken copies with DFT energies and forces, so we can test any model against DFT on our own MOFs without running DFT ourselves.' },

{ term: 'uMOF-MH', aka: [],
  group: 'Crystal shape', needs: ['uMOF', 'CHGNet'],
  short: 'The machine-learned potential the uMOF authors trained on their MOF data, with dispersion.',
  long: 'On our MOFs it is about eight times closer to DFT than CHGNet, matches the laboratory crystals as often, and gives 20 of the 21 undefined MOFs a shape. Making it our main energy model is proposed to the guide.' },

{ term: 'lowest-energy face', aka: ['lowest-energy faces'],
  group: 'Crystal shape', needs: ['surface energy'],
  short: 'The face family with the smallest surface energy. It usually becomes the largest face of the crystal.',
  long: 'For 152 of the 171 named CHGNet shapes it is also the largest face. Across three energy models it is far more stable than the shape class, so it is what we claim.' },

{ term: 'Zingg class', aka: ['Zingg classes', 'shape class', 'Zingg rule'],
  group: 'Crystal shape', needs: [],
  short: 'A name for a crystal from two ratios of its three sizes a ≥ b ≥ c: long if b/a &lt; 2/3, flat if c/b &lt; 2/3. Long and flat: lath; long: needle or rod; flat: plate; neither: block or prism.',
  long: 'Because the cut at 2/3 is fixed, a crystal with a ratio near 2/3 can change name with a small change in energy; that is why the class is less stable across models than the largest face.' },

{ term: 'chemical potential', aka: ['water chemical potential', 'Δμ'],
  group: 'Crystal shape', needs: ['surface energy'],
  short: 'The energy it costs to take one molecule from its surroundings (a gas, a liquid) and put it somewhere else: in effect, the price of that molecule.',
  long: 'A surface energy computed with water caps depends on where the water comes from. Water from a free molecule at 0 K is the cheapest there is (Δμ = 0); from liquid water at 25 °C it is 0.57 eV dearer per molecule (Δμ = −0.57 eV, NIST-JANAF and CODATA tables). The surface energy is then γ(Δμ) = γ<sub>0 K</sub> − nΔμ/2A, where n is the number of water caps on area A.' },

{ term: 'water cap', aka: ['water caps', 'water capping', 'heterolytic capping', 'healed slab'],
  group: 'Crystal shape', needs: ['slab', 'linker'],
  short: 'The OH⁻ and H⁺ added to a cut surface to close the metal–linker bonds the cut broke: one water molecule, split in two, per broken bond.',
  long: 'It mimics the solvent that covers a real crystal surface. The rule used in the team notebook put two H on an oxygen that lost two bonds (K12); since 15 November an oxygen gets at most one H and the surplus forms a water molecule bound to the metal.' },

{ term: 'GNN', aka: ['graph neural network', 'GNN surrogate'],
  group: 'Statistics', needs: ['CHGNet'],
  short: 'A neural network that reads a structure as a graph of atoms and bonds; here it is trained to predict a slab\'s relaxed surface energy without the slow relaxation.',
  long: 'It is scored by leave-MOF-out cross-validation against simple baselines. In the team notebook a straight line fitted to broken bonds per area beat it (mean absolute error 0.090 against 0.137 J/m²).' },

{ term: 'modulator', aka: ['modulators', 'coordination modulator'],
  group: 'Crystal shape', needs: ['linker'],
  short: 'A molecule with one binding group, such as acetic or benzoic acid, added to a MOF synthesis to compete with the linker and slow or redirect growth.',
  long: 'It caps metal sites on some faces more than others, so it changes which faces survive: HKUST-1 goes from octahedron to cube as more lauric acid is added, and UiO-66 forms octahedra only with a modulator. No model on this site contains one.' },

{ term: 'additive', aka: ['additives'],
  group: 'Crystal shape', needs: ['modulator'],
  short: 'Any extra chemical put into a MOF synthesis that is not part of the framework, such as a modulator acid, a surfactant or a polymer.',
  long: 'An additive sticks to some crystal faces more than others and slows them down, so it changes the crystal shape: UiO-66 grown with nothing added forms cubes, and with benzoic acid it forms octahedra. The structure-only models on this site contain no additive, which is why they are scored separately on crystals grown with and without one.' },

{ term: 'diffusion length', aka: ['diffusion lengths'],
  group: 'Crystal shape', needs: ['crystal morphology'],
  short: 'The volume of a crystal divided by its surface area, L = V/A: the usual measure of how far a gas must travel to fill a particle.',
  long: 'For a sphere it is one third of the radius. The time to fill a crystal grows with L², so a thin plate fills faster than a cube of the same volume. It is a geometric indicator, not a measured diffusion rate.' },

{ term: 'open fraction', aka: ['open fractions'],
  group: 'Crystal shape', needs: ['termination'],
  short: 'The share of a crystal face where a gas molecule (CO₂ or N₂, treated as a sphere) can sit without touching a framework atom.',
  long: 'It is computed on the plane where the crystal most likely stops (its lowest-energy termination). It says how open a face looks to the gas, not whether that opening leads into the pores.' },

{ term: 'Phase 1', aka: ['Phase 1b', 'Phase 2', 'Phase 3', 'Phase 4'],
  group: 'Crystal shape', needs: ['BFDH'],
  short: 'Names of the steps of the crystal-shape work (Part II): 1 symmetry and BFDH, 1b changing the cell, 2 the mathematics, 3 faces from the periodic graph, 4 surface energies.',
  long: 'They are steps inside Part II, not the project phases of the course (Phase I and Phase II). Each has its own page: From a CIF to a shape and Morphology (1), Changing the cell (1b), The mathematics (2), Faces from the graph (3), Surface energy (4).' },

{ term: 'surface energy', aka: ['surface energies'],
  group: 'Energies', needs: ['Miller indices'],
  short: 'The energy cost per unit area of exposing a crystal face, in J/m²; cheap faces become large on the crystal.',
  long: 'Bonds and attractions that cross the face are missing at a surface, so making it costs energy. MOF faces are cheap (MOF-5 {100}: 0.148 J/m² with the force field) because few bonds cross any plane of an open framework.' },

{ term: 'force field', aka: ['force fields', 'UFF', 'Universal Force Field'],
  group: 'Energies', needs: [],
  short: 'A fixed formula that gives the energy of a set of atoms from their positions, with one set of parameters per element.',
  long: 'The Universal Force Field (UFF, Rappé et al. 1992) covers every element. Phase 4 uses it with a flat cost per bond plus a Lennard-Jones term for non-bonded atoms. It is fast (seconds per face) and rough.' },

{ term: 'Lennard-Jones', aka: ['Lennard-Jones potential', 'van der Waals'],
  group: 'Energies', needs: ['force field'],
  short: 'The standard pair formula for atoms that are not bonded: weak attraction at long range, strong repulsion when too close.',
  long: 'E(r) = D[(x/r)^12 − 2(x/r)^6], lowest (−D) at the contact distance x. In the MOF surface energies here it contributes only a few per cent; most of the cost is from bonds cut.' },

{ term: 'DFT', aka: ['density functional theory'],
  group: 'Energies', needs: [],
  short: 'A quantum-mechanical calculation of the electrons in a material; the accurate reference for energies, but slow.',
  long: 'One MOF slab takes hours to days. The project plans a DFT check of a few MOF-5 and UiO-66 faces to decide between the force-field and CHGNet energies, which disagree there.' },

{ term: 'relaxation', aka: ['relaxed', 'unrelaxed'],
  group: 'Energies', needs: ['force field'],
  short: 'Letting atoms move along the forces on them until the forces are almost zero, so the structure reaches a nearby energy minimum.',
  long: 'Surface atoms relax because their neighbours on one side are missing; relaxed surface energies are lower. The Phase 4 force-field energies are unrelaxed; the CHGNet slab energies are relaxed.' },

{ term: 'stoichiometric slab', aka: ['stoichiometric slabs', 'symmetric slab', 'symmetric slabs'],
  group: 'Energies', needs: ['slab', 'termination'],
  short: 'A slab with the same chemical formula as the bulk crystal; a symmetric slab also has the same termination on both faces.',
  long: 'Only for a stoichiometric slab is "slab energy minus the same atoms in bulk" a fair comparison. A symmetric slab gives one surface energy directly (half the excess); for the MOFs here the symmetric slabs that exist are expensive terminations.' },

{ term: 'overfitting', aka: ['overfit', 'fitted to the test set'],
  group: 'Statistics', needs: ['hold-out'],
  short: 'Tuning a free setting until a method matches the examples it is tested on, so it looks better than it will be on new cases.',
  long: 'The BFDH × Wulff blend has one free weight w; with four MOFs any best w would be overfitted. The cure is to choose w on some MOFs and test it on others.' },

{ term: 'Spearman correlation', aka: ['Spearman', 'Spearman ρ', 'rank correlation'],
  group: 'Statistics', needs: [],
  short: 'The correlation of the ranks of two lists: +1 if they always rise together, 0 if unrelated, −1 if one rises as the other falls.',
  long: 'Using ranks instead of raw values makes it robust to outliers and to curved but steady relations. Used on the Spectrum ↔ Shape page.' },

{ term: 'permutation test', aka: ['permutation p-value', 'permutations'],
  group: 'Statistics', needs: [],
  short: 'A p-value found by shuffling one list many times and counting how often chance gives a relation as strong as the real one.',
  long: 'No formula or assumption about the data is needed. The Spectrum ↔ Shape page uses 10 000 shuffles.' },

{ term: 'bootstrap', aka: ['bootstrap interval', 'bootstrap resamples'],
  group: 'Statistics', needs: [],
  short: 'Estimating how much a number could vary by recomputing it on many random re-draws of the same data.',
  long: 'Draw the data with replacement, recompute, repeat 5 000 times, and keep the middle 95% as the interval.' },

{ term: 'finite particle', aka: ['finite particles', 'torus', 'periodic tiling'],
  group: 'Graph theory', needs: ['labelled quotient graph', 'supercell'],
  short: 'The quotient graph tiled without wrap-around and cut to a shape, so it has a surface; a torus joins opposite edges and has none.',
  long: 'All first-half spectra were measured on tori. The Spectrum ↔ Shape page measures finite particles shaped as cubes, plates, rods and predicted crystals.' },

{ term: 'taxicab distance', aka: ['taxicab', 'L1 distance'],
  group: 'Graph theory', needs: [],
  short: 'Distance counted as steps along grid directions, like a taxi on city blocks: the sum of the steps along each axis.',
  long: 'In a grid-like net such as pcu, graph distance behaves this way, so an octahedron has a smaller graph diameter than a cube with the same number of blocks.' }

];
