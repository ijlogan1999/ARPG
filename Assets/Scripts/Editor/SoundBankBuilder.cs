using System.Collections.Generic;
using System.IO;
using DrownedStar.Core.Data;
using DrownedStar.Game.Audio;
using UnityEditor;
using UnityEngine;

namespace DrownedStar.Editor
{
    /// <summary>How the clips under Assets/Audio are imported, and the list of them that the game uses.</summary>
    public sealed class SoundBankBuilder : AssetPostprocessor
    {
        private const string Folder = "Assets/Audio/";

        private void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith(Folder)) return;
            var importer = (AudioImporter)assetImporter;
            bool longOne = assetPath.StartsWith(Folder + "music/") || assetPath.StartsWith(Folder + "ambience/") || assetPath.StartsWith(Folder + "stinger/");
            importer.loadInBackground = longOne;
            AudioImporterSampleSettings s = importer.defaultSampleSettings;
            s.loadType = longOne ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = longOne ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.ADPCM;
            s.quality = 0.6f;
            s.preloadAudioData = true;
            importer.defaultSampleSettings = s;
        }

        /// <summary>Fills a bank from sounds.json; every take must exist.</summary>
        public static SoundBank Create(GameDatabase db)
        {
            var all = new List<SoundBank.Entry>();
            foreach (SoundEventDef e in db.SoundsData.Events)
            {
                var clips = new AudioClip[e.Variants];
                for (int i = 0; i < clips.Length; i++)
                {
                    string path = Folder + e.Group + "/" + e.Id + "_" + (i + 1).ToString("00") + ".ogg";
                    clips[i] = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
                    if (clips[i] == null) throw new FileNotFoundException("no clip; run tools/audio/synth.py", path);
                }
                all.Add(new SoundBank.Entry { id = e.Id, clips = clips });
            }
            var bank = ScriptableObject.CreateInstance<SoundBank>();
            bank.Set(all);
            return bank;
        }
    }
}
