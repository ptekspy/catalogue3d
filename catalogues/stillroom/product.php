<?php
$p = json_decode(stream_get_contents(STDIN), true, flags: JSON_THROW_ON_ERROR);
function h($value) { return htmlspecialchars((string)$value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
?>
<header><a href="../index.html">Stillroom</a><span>Photographic collection</span></header>
<main><div class="heading"><div><small><?= h($p['category']) ?></small><h1><?= h($p['name']) ?></h1></div>
<nav><a href="<?= h($p['previous']) ?>" aria-label="Previous product">←</a><a href="<?= h($p['next']) ?>" aria-label="Next product">→</a></nav></div>
<section class="lightbox" aria-label="Object photographs"><figure><?= $p['hero'] ?></figure><?= $p['gallery'] ?></section>
<section class="caption"><p><?= h($p['description']) ?></p><dl><dt>Medium</dt><dd><?= h($p['material']) ?></dd>
<dt>W × D × H</dt><dd><?= h($p['width']) ?> × <?= h($p['depth']) ?> × <?= h($p['height']) ?> mm</dd></dl></section></main>
