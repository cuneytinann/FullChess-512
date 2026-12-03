# Zor pozisyonlar: rok, geçerken alma, terfi, açarak şah, mat/pat, 50 hamle.
# (ad, FEN) -- beklenen sonuçlar python-chess ile hesaplanır, elle sayı yazılmaz.
EDGE = [
    # --- geçerken alma ---------------------------------------------------------------------
    ('ep-yatay-acmaz-1',  '3k4/3p4/8/K1P4r/8/8/8/8 b - - 0 1'),          # d5 sonrası cxd6 şahı açar
    ('ep-yatay-acmaz-2',  '8/8/4k3/8/2p5/8/B2P2K1/8 w - - 0 1'),
    ('ep-yatay-ikipiyon', '8/8/8/8/k2Pp2Q/8/8/3K4 b - d3 0 1'),          # exd3 iki piyonu birden kaldırır: şah açılır
    ('ep-sah-ceker',      '8/8/1k6/2b5/2pP4/8/5K2/8 b - d3 0 1'),
    ('ep-acarak-sah',     '8/8/8/R2pP2k/8/8/8/4K3 w - d6 0 1'),          # exd6 kale a5'i açar
    ('ep-sahtan-kurtar',  '8/8/8/2k5/3Pp3/8/8/4K3 b - d3 0 1'),          # d4 piyonu şah çekiyor; exd3 kurtarır
    ('ep-capraz-acmaz',   '8/1k6/8/8/3Pp3/8/8/4K2B b - d3 0 1'),         # e4 çaprazda bağlı: exd3 yasa dışı
    ('ep-capraz-boyunca', '8/1k6/8/8/4pP2/8/8/4K2B b - f3 0 1'),         # exf3 bağ çizgisi boyunca: yasal
    ('ep-iki-aday',       '4k3/8/8/2PpP3/8/8/8/4K3 w - d6 0 1'),         # c5 ve e5 ikisi de alabilir
    ('ep-siyah-iki-aday', '4k3/8/8/8/2pPp3/8/8/4K3 b - d3 0 1'),
    # --- rok ------------------------------------------------------------------------------
    ('rok-hepsi-beyaz',   'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1'),
    ('rok-hepsi-siyah',   'r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1'),
    ('rok-kisa-sah-ceker','5k2/8/8/8/8/8/8/4K2R w K - 0 1'),
    ('rok-uzun-sah-ceker','3k4/8/8/8/8/8/8/R3K3 w Q - 0 1'),
    ('rok-uzun-mat',      '2nkn3/2p1p3/8/8/8/8/8/R3K3 w Q - 0 1'),        # O-O-O mat
    ('rok-haklar',        'r3k2r/1b4bq/8/8/8/8/7B/R3K2R w KQkq - 0 1'),
    ('rok-engelli',       'r3k2r/8/3Q4/8/8/5q2/8/R3K2R b KQkq - 0 1'),
    ('rok-f1-piyon',      'r3k2r/8/8/8/8/8/6p1/R3K2R w KQkq - 0 1'),     # g2: f1 tehdit, kısa yok
    ('rok-c1-piyon',      'r3k2r/8/8/8/8/8/1p6/R3K2R w KQkq - 0 1'),     # b2: c1 tehdit, uzun yok
    ('rok-b1-tehdit',     'r3k2r/8/8/8/8/8/p7/R3K2R w KQkq - 0 1'),      # a2: yalnız b1 tehdit, uzun var
    ('rok-b1-rakip-at',   'r3k2r/8/8/8/8/8/8/Rn2K2R w KQkq - 0 1'),      # b1 dolu: uzun yok
    ('rok-b1-kendi-at',   'r3k2r/8/8/8/8/8/8/RN2K2R w KQkq - 0 1'),
    ('rok-sahta',         'r3k2r/8/8/8/4r3/8/8/R3K2R w KQkq - 0 1'),
    ('rok-bagli-fil',     'r6k/8/8/8/8/7b/8/R3K2R w KQ - 0 1'),           # f1'i tehdit eden fil bağlı: yine yok
    ('rok-kale-tehdit',   'r3k2r/8/8/8/4b3/8/8/R3K2R w KQkq - 0 1'),     # h1 ve b1 tehditte: ikisi de var
    ('rok-sah-g2',        'r6r/8/8/8/8/8/6k1/R3K2R w KQ - 0 1'),          # rakip şah f1/g1'i tutuyor
    ('rok-at-g1',         'r3k2r/8/8/8/8/5n2/8/R3K2R w KQkq - 0 1'),     # f3 atı e1'e şah çekiyor: rok yok
    ('rok-yalniz-kisa',   'r3k2r/8/8/8/8/8/8/R3K2R w Kk - 0 1'),
    ('rok-kale-yok',      'r3k3/8/8/8/8/8/8/4K2R w Kq - 0 1'),
    # --- terfi ----------------------------------------------------------------------------
    ('terfi-sahtan-kurtar','2K2r2/4P3/8/8/8/8/8/3k4 w - - 0 1'),
    ('terfi-sah-ceker',   '4k3/1P6/8/8/8/8/K7/8 w - - 0 1'),
    ('terfi-at-sah',      '8/P1k5/K7/8/8/8/8/8 w - - 0 1'),
    ('terfi-acarak-sah',  '3bkr2/4P3/8/8/8/8/8/K3R3 w - - 0 1'),          # exd8/exf8: Re1 açılır
    ('terfi-acarak-siyah','k3r3/8/8/8/8/8/4p3/3BKR2 b - - 0 1'),          # exd1/exf1: Re8 açılır
    ('terfi-bagli',       '2b1k3/1P6/K7/8/8/8/8/8 w - - 0 1'),            # b8 yasa dışı, bxc8 yasal
    ('terfi-mat',         'k7/2P5/1K6/8/8/8/8/8 w - - 0 1'),              # c8=Q ve c8=R mat
    ('terfi-kale-al',     'r3k2r/1P6/8/8/8/8/8/4K3 w kq - 0 1'),          # bxa8: siyahın uzun hakkı gider
    ('terfi-siyah-kale-al','4k3/8/8/8/8/8/1p6/R3K2R b KQ - 0 1'),         # bxa1: beyazın uzun hakkı gider
    ('terfi-engelli',     '1n2k3/1P6/8/8/8/8/8/4K3 w - - 0 1'),
    ('terfi-kendi-pat',   'K1k5/8/P7/8/8/8/8/8 w - - 0 1'),
    ('pat-ve-mat',        '8/k1P5/8/1K6/8/8/8/8 w - - 0 1'),
    # --- açarak / çifte şah ---------------------------------------------------------------
    ('acarak-sah',        '8/8/1P2K3/8/2n5/1q6/8/5k2 b - - 0 1'),
    ('cifte-sah',         '8/8/2k5/5q2/5n2/8/5K2/8 b - - 0 1'),
    # --- tek yasal hamle türleri (mat/pat sayımı) -------------------------------------------
    ('ep-bagli-sah',      '8/8/8/8/k2pP3/8/2K5/1Q6 b - e3 0 1'),
    ('mat-konumu',        'R5k1/5ppp/8/8/8/8/8/6K1 b - - 0 1'),             # yüklenir yüklenmez '#'
    ('pat-konumu',        'k7/8/1Q6/8/8/8/8/K7 b - - 0 1'),
    # --- standart zor pozisyonlar -------------------------------------------------------------
    ('kiwipete',          'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1'),
    ('perft-4',           'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1'),
    ('perft-5',           'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8'),
]

# 50 hamle kuralı (yalnız FIFTY sürümleri): yarım hamle sayacı 99'dan başlar.
FIFTY = [
    ('50-sessiz',         '4k3/8/8/8/8/8/8/R3K3 w Q - 99 120'),          # her sessiz hamle '=' ; rok da sayılır
    ('50-piyon-sifirlar', '4k3/8/8/8/8/8/P7/4K3 w - - 99 120'),
    ('50-alma-sifirlar',  '4k3/8/8/8/8/8/r7/R3K3 w - - 99 120'),
    ('50-terfi-sifirlar', '4k3/P7/8/8/8/8/8/4K3 w - - 99 120'),
    ('50-ep-sifirlar',    '4k3/8/8/3pP3/8/8/8/4K3 w - d6 99 120'),
    ('50-mat-onde',       '6k1/5ppp/8/8/8/8/8/R5K1 w - - 99 120'),       # Ra8# : 100. yarım hamle mat -> '#'
    ('50-rok-mat',        '2nkn3/2p1p3/8/8/8/8/8/R3K3 w Q - 99 120'),     # O-O-O# : 100. yarım hamle mat
    ('50-siyah-mat',      'r5k1/8/8/8/8/8/5PPP/6K1 b - - 99 120'),       # ...Ra1#
    ('50-sah-mat-degil',  '6k1/5pp1/8/8/8/8/8/R5K1 w - - 99 120'),       # Ra8+ ama kaçış var -> '='
    ('50-pat',            'k7/8/8/1Q6/8/8/8/K7 w - - 99 120'),            # Qb6 pat -> '='
    ('50-98',             '4k3/8/8/8/8/8/8/R3K3 w - - 98 120'),          # 99'da oyun sürmeli, 100'de biter
    ('50-90',             'r3k3/8/8/8/8/8/8/R3K3 w Qq - 90 120'),        # 10 yarım hamle yürüyüş
]

# Senaryolar: (ad, FEN, giriş dizisi). Her girişin beklentisi yine python-chess'ten; reddedilmesi
# gerekenler de dizide durur (ör. şah gidip gelince rok).
SCRIPTS = [
    ('sen-sah-gidip-gelir', 'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
        ['e1f1', 'e8f8', 'f1e1', 'f8e8', 'e1g1', 'e1c1', 'a1b1', 'e8g8', 'e8c8', 'h8g8']),
    ('sen-kale-gidip-gelir', 'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
        ['a1a2', 'h8h7', 'a2a1', 'h7h8', 'e1c1', 'e1g1', 'e8g8', 'e8c8']),
    ('sen-ep-hemen', '4k3/8/8/8/1p6/8/P7/4K3 w - - 0 1', ['a2a4', 'b4a3', 'e1d2']),
    ('sen-ep-gecikmeli', '4k3/8/8/8/1p6/8/P7/4K3 w - - 0 1', ['a2a4', 'e8d8', 'e1d1', 'b4a3', 'd8c7']),
    ('sen-ep-cift-adim-gerisi', '4k3/2p5/8/3P4/8/8/8/4K3 b - - 0 1', ['c7c5', 'd5c6', 'e8d8']),
    ('sen-terfi-alip-rok', 'r3k2r/1P6/8/8/8/8/8/R3K2R w KQkq - 0 1', ['b7a8n', 'e8c8', 'e8g8', 'e1c1']),
    ('sen-rokta-gecilen-kare', 'r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1',
        ['e1g1', 'a8d8', 'g1h1', 'e8c8', 'e8g8', 'd8d1', 'f1d1', 'h8h1']),
]
