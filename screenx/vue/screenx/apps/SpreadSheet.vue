<template>
    <screenx-template>
        <template #page>
            <div ref="sheet" id="sheet"></div>
        </template>
    </screenx-template>
</template>

<style>
    #sheet{
/*        height: 100%;*/
        top: 0;
        bottom: 0;
        left: 0;
        right: 0;
        position: absolute;
        overflow: hidden;
    }

    body>iframe{
        display: none;
    }
</style>

<script>
    // import {ref, watch} from "vue";
    // import "@univerjs/design/lib/index.css";
    // import "@univerjs/ui/lib/index.css";
    // import "@univerjs/docs-ui/lib/index.css";
    // import "@univerjs/sheets-ui/lib/index.css";
    // import "@univerjs/sheets-formula/lib/index.css";
    // import "@univerjs/sheets-numfmt/lib/index.css";

    // import { Univer, LocaleType } from "@univerjs/core";
    // import { defaultTheme, enUS as UniverDesignEnUS } from "@univerjs/design";
    // import { UniverDocsPlugin } from "@univerjs/docs";
    // import { UniverDocsUIPlugin, enUS as UniverDocsUIEnUS } from "@univerjs/docs-ui";
    // import { UniverFormulaEnginePlugin } from "@univerjs/engine-formula";
    // import { UniverRenderEnginePlugin } from "@univerjs/engine-render";
    // import { UniverSheetsPlugin, enUS as UniverSheetsEnUS } from "@univerjs/sheets";
    // import { UniverSheetsFormulaPlugin } from "@univerjs/sheets-formula";
    // import { UniverSheetsUIPlugin, enUS as UniverSheetsUIEnUS } from "@univerjs/sheets-ui";
    // import { UniverUIPlugin, enUS as UniverUiEnUS } from "@univerjs/ui";
    // import { UniverSheetsNumfmtPlugin, enUS as UniverSheetsNumfmtEnUS } from '@univerjs/sheets-numfmt';


    export default {
        setup(){
            // const sheet = ref(null);
            // watch(sheet, function(){
            //     const univer = new Univer({
            //         theme: defaultTheme,
            //         locale: LocaleType.EN_US,
            //         locales: {
            //             [LocaleType.EN_US]: {
            //                 ...UniverSheetsEnUS,
            //                 ...UniverDocsUIEnUS,
            //                 ...UniverSheetsUIEnUS,
            //                 ...UniverUiEnUS,
            //                 ...UniverDesignEnUS,
            //                 ...UniverSheetsNumfmtEnUS,
            //             },
            //         }
            //     });

            //     // core plugins
            //     univer.registerPlugin(UniverRenderEnginePlugin);
            //     univer.registerPlugin(UniverFormulaEnginePlugin);
            //     univer.registerPlugin(UniverUIPlugin, {
            //       container: "sheet",
            //       header: true,
            //       toolbar: true,
            //       footer: true,
            //     });

            //     // doc plugins
            //     univer.registerPlugin(UniverDocsPlugin, {
            //       hasScroll: false,
            //     });
            //     univer.registerPlugin(UniverDocsUIPlugin);

            //     // sheet plugins
            //     univer.registerPlugin(UniverSheetsPlugin);
            //     univer.registerPlugin(UniverSheetsUIPlugin);
            //     univer.registerPlugin(UniverSheetsFormulaPlugin);
            //     univer.registerPlugin(UniverSheetsNumfmtPlugin);

            //     univer.createUniverSheet({});
            // });

            return {
                // sheet
            };

            // console.log(univer);
        }
    }
</script>
