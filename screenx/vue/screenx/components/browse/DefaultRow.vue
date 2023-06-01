<template>
    <div class="object col">
        
        <!-- <div class="header"><a :href="hrefDetail">{{object._label}}</a></div> -->
        <div class="sx-object-title">
            <a :href="cfg.urls.detail.replace('0000', object.pk)" class="left sx-id">
                ID<div class="sx-id-spacer"></div>{{ object.pk }}
            </a>
            <div class="right">
                <slot name="actions"></slot>
            </div>
        </div>
        <q-card>
            <q-card-section>
                <q-markup-table flat>
                    <tbody>
                        <tr :key="r" v-for="r in rows">
                            <td>{{r.key}}</td>
                            <td>{{r.value}}</td>
                        </tr>
                    </tbody>
                </q-markup-table>
            </q-card-section>
        </q-card>
    </div>
</template>

<style scoped>
    .header{
        font-size: 1.3em;
        font-weight: bold;
    }

    #objects .object{
        min-width: 300px;
    }
</style>

<script>
    // const cfg = document.browseCfg;
    export default {
        props: ["object", "filters", "labels", "cfg"],
        computed: {
            rows(){
                const res = [];
                for(const key of Object.keys(this.object)){
                    const value = this.object[key];
                    if(!key.startsWith("_") && key != "pk" && key != "id" && value && (value.constructor === String || value.constructor === Number)){
                        const k = this.labels[key] || key;
                        res.push({
                            key: k,
                            value
                        });
                    }
                }
                return res;
            },
        },
    }
</script>