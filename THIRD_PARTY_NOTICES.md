# Third-party notices

sing-vst's own source code is licensed under Apache-2.0 (`LICENSE`). The components below are used by the plugin, CLI or Python training toolkit. ONNX Runtime's MIT licence text is also copied next to built binaries as `onnxruntime-LICENSE.txt` by CMake (D-026).

Guide vocoder note: G-005 was answered `use-tiger` and RUN 5's packed voice uses TIGER's bundled vocoder `dsvocoder/tgm_hifigan.onnx` (D-035), not the openvpi fallback vocoder, so no openvpi component section applies (S-018 includes it only if used).

## JUCE 9.0.3

Licence: AGPLv3 or commercial (JUCE 9 dual licence; distributed binaries are under AGPLv3 unless the user holds a commercial JUCE licence)
Source (pinned): https://github.com/juce-framework/JUCE/blob/9.0.3/LICENSE.md

    # The JUCE Framework

    The JUCE Framework is an open source framework licensed under a combination of
    open source and commercial licences.

    The JUCE Framework modules are dual-licensed under the
    [AGPLv3](https://www.gnu.org/licenses/agpl-3.0.en.html) and the commercial [JUCE
    licence](https://juce.com/legal/juce-9-licence/).

    ## The JUCE Licence

    If you are not licensing the JUCE Framework modules under the
    [AGPLv3](https://www.gnu.org/licenses/agpl-3.0.en.html) then by downloading,
    installing, or using the JUCE Framework, or combining the JUCE Framework with
    any other source code, object code, content or any other copyrightable work, you
    agree to the terms of the [JUCE 9 End User Licence
    Agreement](https://juce.com/legal/juce-9-licence/), and all incorporated terms
    including the [JUCE Privacy Policy](https://juce.com/legal/juce-privacy-policy/)
    and the [JUCE Website Terms of
    Service](https://juce.com/legal/juce-website-terms-of-service/), as applicable,
    which will bind you. If you do not agree to the terms of this Agreement, we will
    not license the JUCE Framework to you, and you must discontinue the installation
    or download process and cease use of the JUCE Framework.

    THE JUCE FRAMEWORK IS PROVIDED "AS IS" WITHOUT ANY WARRANTY, AND ALL WARRANTIES,
    WHETHER EXPRESSED OR IMPLIED, INCLUDING WARRANTY OF MERCHANTABILITY OR FITNESS
    FOR A PARTICULAR PURPOSE, ARE DISCLAIMED.

    For more information, visit the [JUCE website](https://juce.com).

    Full licence terms:
    - [JUCE 9 End User Licence Agreement](https://juce.com/legal/juce-9-licence/)
    - [JUCE Privacy Policy](https://juce.com/legal/juce-privacy-policy/)
    - [JUCE Website Terms of Service](https://juce.com/legal/juce-website-terms-of-service/)

    The terms of the JUCE End User Licence Agreement define how you can use JUCE,
    and it is written to be as clear as possible. If you have a question, please
    review the [Licensing FAQ](https://juce.com/get-juce/#licensing-faq) and the
    EULA itself first; most questions are answered there. If you need confirmation
    that your specific usage of JUCE falls within the terms of the EULA, you must
    obtain your own legal advice. The JUCE team cannot provide compliance
    confirmations, nor any other legal advice.

    ## The JUCE Framework Dependencies

    The JUCE modules, examples, bundled applications, and build system contain
    third-party software. A complete inventory of these dependencies, including
    their versions, licences, and the locations where they are vendored into this
    repository, is maintained in an SPDX software bill of materials:
    [JUCE.spdx.json](JUCE.spdx.json).

    The JUCE examples are licensed under the terms of the
    [ISC license](http://www.isc.org/downloads/software-support-policy/isc-license/).

## ONNX Runtime 1.31.0

Licence: MIT
Source (pinned): https://github.com/microsoft/onnxruntime/blob/v1.31.0/LICENSE

    MIT License

    Copyright (c) Microsoft Corporation

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

## nlohmann/json 3.12.0

Licence: MIT
Source (pinned): https://github.com/nlohmann/json/blob/v3.12.0/LICENSE.MIT

    MIT License 

    Copyright (c) 2013-2025 Niels Lohmann

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

## CMUdict 74790861f652b15e4ac49015a90074ad62a27690

Licence: CMUdict licence (BSD-style)
Source (pinned): https://github.com/cmusphinx/cmudict/blob/74790861f652b15e4ac49015a90074ad62a27690/LICENSE

    Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved.

    Redistribution and use in source and binary forms, with or without
    modification, are permitted provided that the following conditions
    are met:

    1. Redistributions of source code must retain the above copyright
       notice, this list of conditions and the following disclaimer.
       The contents of this file are deemed to be source code.

    2. Redistributions in binary form must reproduce the above copyright
       notice, this list of conditions and the following disclaimer in
       the documentation and/or other materials provided with the
       distribution.

    This work was supported in part by funding from the Defense Advanced
    Research Projects Agency, the Office of Naval Research and the National
    Science Foundation of the United States of America, and by member
    companies of the Carnegie Mellon Sphinx Speech Consortium. We acknowledge
    the contributions of many volunteers to the expansion and improvement of
    this dictionary.

    THIS SOFTWARE IS PROVIDED BY CARNEGIE MELLON UNIVERSITY ``AS IS'' AND
    ANY EXPRESSED OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO,
    THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
    PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL CARNEGIE MELLON UNIVERSITY
    NOR ITS EMPLOYEES BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
    SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
    LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
    DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
    THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
    (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
    OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

## RVC 81eed5e8f68b6bed1789f682fe78cdd324495afc

Licence: MIT (code); the RVC pretrained base models used at training time are trained on VCTK (D-026, C-001, C-031)
Source (pinned): https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/blob/81eed5e8f68b6bed1789f682fe78cdd324495afc/LICENSE

    MIT License

    Copyright (c) 2023 liujing04
    Copyright (c) 2023 源文雨
    Copyright (c) 2023 Ftps

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

## TIGER DiffSinger v102 voicebank

Licence: CC BY-NC-ND 4.0 with a Commons Clause (repository `LICENSE.md`) together with the pack's `extra/LICENSE.md` MIT-style non-commercial terms (C-037, D-026).
Source (pinned): https://github.com/spicytigermeat/tiger_diffsinger/blob/988ec2c2dd23b7b28c448e1a6db710bfa20c5583/LICENSE.md and https://github.com/spicytigermeat/tiger_diffsinger/blob/988ec2c2dd23b7b28c448e1a6db710bfa20c5583/character_usage_tos.md

Restriction: **personal, non-commercial use only** — no commercial use and no redistribution of the voicebank. The voicebank is never committed to this repository, bundled into release artefacts or redistributed (D-026, C-037). Voice packages built from it stay on the owner's machine or in private owner-controlled storage only. Per the terms summary recorded in C-037, personal non-commercial use is free; the pack's extra terms forbid commercial and harmful uses.
