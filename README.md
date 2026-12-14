# OctoPie Patcher

Ferramenta que torna o **OctoPie** (o jogo do OctoPie da Game Shakers / Nickelodeon, `com.mtvn.octopie`, Unity 5.3, 2016) instalável e jogável em Androids modernos.

> **Testado no Moto G42 (Android 13)**: menu, música, fases, loja e progressão funcionando.

## Aviso importante (leia antes)

Este repositório **não contém nenhum arquivo do jogo** - nem APK, nem OBB, nem assets, nem código decompilado. Ele contém apenas:

- um script de automação (`tools/patch_octopie.py`)
- stubs Java escritos do zero (`tools/stubs/`)
- esta documentação

O jogo é propriedade da Viacom/Nickelodeon. Você precisa da **sua própria cópia** do `.xapk` original (versão final 2.0.0, código 176) para usar o script. Use apenas para uso pessoal/preservação - não redistribua o APK patcheado.

## Por que o jogo não roda em Android novo?

O APK é de 2016 e tem 5 problemas clássicos:

| # | Problema | Efeito |
|---|---|---|
| 1 | `targetSdkVersion=22` | Android 14+ recusa a instalação (mínimo exigido: 23) |
| 2 | OBB obrigatório em `Android/obb/` | Inacessível para gerenciadores de arquivos no Android 11+ |
| 3 | SDKs mortos (HockeyApp, Upsight) chamados via JNI | `ClassNotFoundException` no loop de render após removê-los |
| 4 | Assets comprimidos (deflate) no APK | O Unity 5.3 não consegue descomprimir arquivos grandes na inicialização - **trava na tela de splash** |
| 5 | Sem `largeHeap` / fullscreen | Falta de memória ao carregar a fase / barra de status cortando a tela |

## O que o script faz

```
[1/9] abre o .xapk       -> base.apk + main.obb
[2/9] apktool d         -> resources, smali, assets
[3/9] AndroidManifest    -> remove HockeyApp/Upsight/permissões mortas,
                            largeHeap, fullscreen, exported, cleartext
[4/9] apktool.yml        -> minSdk 21 / targetSdk 28
[5/9] OBB               -> embute nos assets, junta os 168 splits,
                            settings.xml useObb=False
[6/9] stubs Java        -> javac + d8 => classes2.dex
[7/9] apktool b         -> APK reconstruído
[8/9] reescreve o zip    -> assets/bin/Data SEM compressão + classes2.dex
[9/9] uber-apk-signer   -> assinatura v1 + v2 + v3
```

Cada etapa existe por um motivo descoberto na prática:

- **targetSdk 28 (não 34)**: o player antigo do Unity usa comportamentos legados (storage legado, sem exigências de `exported` etc.). 28 instala do Android 5 ao 16+ e é o maior valor que o jogo ainda aceita sem quebrar.
- **OBB embutido**: o jogo deixa de precisar da pasta `Android/obb`, impossível de escrever no Android 11+.
- **Split merge**: o OBB guarda `sharedassets1.assets` fatiado em `split0..split167`. Juntos formam um arquivo só; soltos, o Unity não acha.
- **Assets STORED**: comprimido, o Unity trava ao descomprimir ~167 MB na inicialização.
- **Stubs**: o C# compilado do jogo chama classes Java que existiam no APK original. Removidas (por serem SDKs mortos), é preciso que os nomes existam e os métodos respondam - senão exceção a cada frame.
- **largeHeap**: dobra o heap máximo disponível para o app.

## Requisitos

- Windows, Linux ou macOS
- **Python 3.8+**
- **JDK 8+** (`java` e `javac` no PATH)
- ~2 GB de espaço livre em disco
- Internet (as ferramentas são baixadas uma vez)

## Como usar

### No PC (local)

```bash
git clone <este repo>
cd OctoPie-Patcher/tools

python patch_octopie.py --xapk "caminho/para/OctoPie+-+a+GAME+SHAKERS+App_2.0.0_APKPure.xapk"
```

O script baixa sozinho o `apktool`, o `uber-apk-signer`, o `r8` e o `android-stub.jar` na pasta `tools/`, e no final gera `OctoPie-Modern-FINAL.apk` (~215 MB).

### No celular (sem instalar nada)

Nada precisa rodar no celular - o GitHub Actions faz o trabalho pesado:

1. Faça um fork deste repositório (ou use o seu)
2. Coloque o `.xapk` em algum link acessível (Drive, Dropbox...) - ou suba o arquivo no fork
3. Vá em **Actions** -> **Patch OctoPie** -> **Run workflow**
4. Se usar link, cole a URL no campo `xapk_url`
5. Aguarde ~10 minutos e baixe o APK pronto em **Artifacts** (funciona no navegador do celular)

Quem tem Termux pode rodar localmente (`pkg install python openjdk-17`), mas não é recomendado - precisa de RAM e espaço que o Actions resolve de graça.

### Instalar no celular

1. Copie o APK para o celular
2. Abra e permita "instalar de fontes desconhecidas"
3. Precisa de ~500 MB livres
4. O primeiro launch demora (carrega ~200 MB de assets)

Se aparecer "app não instalado": desinstale versões antigas do OctoPie, verifique espaço, desative temporariamente o Play Protect.

## Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| Tela preta após o splash | assets comprimidos | conferir etapa [8/9] (STORED) |
| Fecha ao entrar na fase | falta de heap / memória | conferir `largeHeap` (etapa [3/9]) |
| `ClassNotFoundException: net.hockeyapp...` | stubs não incluídos | conferir classes2.dex |
| Trava no logo Game Shakers antes do menu | splits não unidos | conferir etapa [5/9] |
| Barra preta em cima | tema não-fullscreen | conferir tema (etapa [3/9]) |

## Bugs conhecidos do original (não causados pelo patch)

- **Travamento no nível de festa/bônus** ao acertar os moradores - bug do próprio jogo de 2016, reproduzível no original. Contorne reiniciando pelo menu.
- Animações do polvo usam clipes do Animator que não existem mais em builds de preservação - não afeta o jogo.

## Como isso foi descoberto

Semanas de engenharia reversa: extração do XAPK, decompilação do C#, análise do logcat do dispositivo, bisseção de cada trava. O script é o resumo de tudo que funcionou.

## Licença

O código deste repositório (script + stubs) é MIT - veja `LICENSE`. Nenhum conteúdo do jogo está coberto: ele pertence à Viacom/Nickelodeon.
